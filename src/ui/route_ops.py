"""Real-world Banda Aceh OSM routing, A*/UCS comparison, geocoding, and GA corridor mapping."""

from __future__ import annotations

import random
from typing import Any, Dict, List, Optional, Sequence

import numpy as np

from src.data_loader import DANGER_POINTS, MATRIX_CACHE, SHELTERS, Location
from src.ga_solver import GASettings, TsunamiVRPGeneticAlgorithm
from src.geocoding import resolve_banda_aceh_location
from src.graph_model import build_banda_aceh_graph
from src.heuristics import closest_shelter_heuristic, verify_admissibility
from src.osm_router import build_live_matrix_data, compute_ga_routes_for_map, get_cached_banda_aceh_graph, route_from_coordinates
from src.osm_search import compare_osm_ucs_astar
from src.search import compare_algorithms
from src.ui.geolocation import validate_banda_aceh_coords
from src.ui.labels import humanize_danger_id, humanize_shelter_id, humanize_truck_label
from src.ui.real_map import render_real_leaflet_map
from src.ui.spatial_map import build_ga_convergence_figure, render_banda_aceh_map_svg, render_osm_map_svg

_TRUCK_CORRIDOR_COLORS = ("#4FB3DA", "#34D399", "#FBBF24", "#98D5EE", "#F472B6", "#60A5FA")


class RoutingAndOptimizationService:
    """Connects Banda Aceh 25k-node OSM graph, live SQLite blockades/capacities, and Leaflet maps."""

    def __init__(self, db: Any):
        self.db = db

    def _live_spatial_context(self) -> Dict[str, Any]:
        shelters = self.db.list_shelters()
        demands = self.db.list_hazard_demands()
        blocked = self.db.list_blocked_zones(active_only=True)
        blocked_tuples = [(float(b["lat"]), float(b["lon"]), float(b["radius_m"])) for b in blocked]
        open_shelter_locs = [
            Location(
                id=s["shelter_id"],
                name=s["name"],
                lat=float(s["lat"]),
                lon=float(s["lon"]),
                kind="shelter",
                quantity=max(0, int(s["remaining_capacity"])),
            )
            for s in shelters
            if s["status"] == "OPEN" and int(s["remaining_capacity"]) > 0
        ]
        if not open_shelter_locs:
            open_shelter_locs = list(SHELTERS)
        return {
            "shelters": shelters,
            "demands": demands,
            "blocked": blocked,
            "blocked_tuples": blocked_tuples,
            "open_shelter_locs": open_shelter_locs,
        }

    def run_route_comparison(self, start_node: str, blocked_edges: Optional[Sequence[str]] = None) -> Dict[str, Any]:
        """Conceptual 15-node graph UCS vs A* baseline comparison."""
        try:
            graph = build_banda_aceh_graph()
            cleaned_start = (start_node or "").strip()
            if cleaned_start not in graph.nodes:
                return {"ok": False, "error": f"Simpul '{cleaned_start}' tidak ditemukan.", "map_svg": render_banda_aceh_map_svg()}

            applied_blocks = list(blocked_edges or ())
            for raw in applied_blocks:
                if "-" not in raw:
                    continue
                a, b = (part.strip() for part in raw.split("-", 1))
                for edge in graph.adjacency.get(a, []):
                    if edge.destination == b:
                        edge.is_passable = False
                for edge in graph.adjacency.get(b, []):
                    if edge.destination == a:
                        edge.is_passable = False

            admissibility = verify_admissibility(graph, closest_shelter_heuristic)
            res = compare_algorithms(graph, cleaned_start)
            ucs = res["UCS"]
            astar = res["A*"]
            savings = (
                ((ucs.nodes_expanded - astar.nodes_expanded) / ucs.nodes_expanded) * 100.0
                if ucs.nodes_expanded > 0
                else 0.0
            )
            is_identical = abs(ucs.total_cost - astar.total_cost) < 1e-5
            map_svg = render_banda_aceh_map_svg(
                highlight_path=astar.path if astar.path else None,
                blocked_edges=applied_blocks,
            )
            summary_md = (
                f"**Jalur Graf {cleaned_start} → {astar.target_shelter}:** Biaya `{astar.total_cost:.4f}`, Hemat `{savings:.1f}%`"
                if astar.path
                else f"Tidak ada jalur aman dari `{cleaned_start}`."
            )
            rows = [
                ["Uniform Cost Search (UCS)", round(float(ucs.total_cost), 4) if np.isfinite(ucs.total_cost) else "∞", ucs.nodes_expanded, round(float(ucs.execution_time_ms), 3)],
                ["A* Search (Euclidean)", round(float(astar.total_cost), 4) if np.isfinite(astar.total_cost) else "∞", astar.nodes_expanded, round(float(astar.execution_time_ms), 3)],
            ]
            return {
                "ok": True,
                "astar_cost": float(astar.total_cost),
                "ucs_cost": float(ucs.total_cost),
                "savings_pct": savings,
                "map_svg": map_svg,
                "summary_md": summary_md,
                "comparison_rows": rows,
                "is_admissible": admissibility["is_admissible"],
                "is_identical_cost": is_identical,
            }
        except Exception as exc:
            return {"ok": False, "error": str(exc), "map_svg": render_banda_aceh_map_svg(), "summary_md": str(exc), "comparison_rows": []}

    def run_real_osm_comparison(
        self, *, location_query: str = "", origin_lat: Optional[float] = None, origin_lon: Optional[float] = None, congestion_factor: float = 1.2,
    ) -> Dict[str, Any]:
        """Run heapq UCS vs A* Haversine on the real 25k-node Banda Aceh road graph."""
        ctx = self._live_spatial_context()
        try:
            resolved_name = location_query.strip() if location_query else ""
            if origin_lat is not None and origin_lon is not None and not resolved_name:
                lat, lon = float(origin_lat), float(origin_lon)
                resolved_name = f"GPS ({lat:.5f}, {lon:.5f})"
            elif resolved_name:
                geo = resolve_banda_aceh_location(resolved_name, allow_network=True)
                if geo.get("ok"):
                    lat, lon = float(geo["lat"]), float(geo["lon"])
                    resolved_name = str(geo["display_name"])
                elif origin_lat is not None and origin_lon is not None:
                    lat, lon = float(origin_lat), float(origin_lon)
                else:
                    return {
                        "ok": False,
                        "map_html": render_real_leaflet_map(shelters=ctx["shelters"], hazard_demands=ctx["demands"], blocked_zones=ctx["blocked"]),
                        "summary_md": f"**Lokasi Tidak Ditemukan:** {geo.get('error')}",
                        "comparison_rows": [],
                    }
            else:
                lat, lon = DANGER_POINTS[0].lat, DANGER_POINTS[0].lon
                resolved_name = DANGER_POINTS[0].name

            graph = get_cached_banda_aceh_graph()
            cong = float(congestion_factor) if congestion_factor is not None else 1.2
            res = compare_osm_ucs_astar(
                origin_lat=lat, origin_lon=lon, blocked_zones=ctx["blocked_tuples"] or None,
                congestion_factor=cong, open_shelters=ctx["open_shelter_locs"], graph=graph,
            )
            if not res.get("ok"):
                return {
                    "ok": False,
                    "map_html": render_real_leaflet_map(
                        shelters=ctx["shelters"], hazard_demands=ctx["demands"], blocked_zones=ctx["blocked"], origin_pin=(lat, lon, resolved_name),
                    ),
                    "summary_md": f"**Rute Terputus:** {res.get('error')}",
                    "comparison_rows": [],
                }

            map_html = render_real_leaflet_map(
                shelters=ctx["shelters"],
                hazard_demands=ctx["demands"],
                blocked_zones=ctx["blocked"],
                routes=[
                    {
                        "label": f"Rute Optimal A*: {resolved_name} → {res['target_shelter']} ({res['distance_km']} km)",
                        "color": "#4FB3DA",
                        "polyline": res["polyline"],
                    }
                ],
                origin_pin=(lat, lon, resolved_name),
            )
            streets = ", ".join(res.get("street_names") or ["Jaringan Jalan Banda Aceh"])
            summary_md = (
                f"### Rute Jalan Raya Banda Aceh (`{res['osm_node_count']:,}` simpul jalan)\n"
                f"- **Titik Asal:** {resolved_name} (`{lat:.5f}, {lon:.5f}`)\n"
                f"- **Shelter Tujuan:** {humanize_shelter_id(res['target_shelter'])} — {res['target_shelter_name']}\n"
                f"- **Jarak & Estimasi:** `{res['distance_km']:.3f} km` · Berkendara `{res['drive_time_min']:.2f} mnt` · Jalan Kaki `{res['walk_time_min']:.2f} mnt`\n"
                f"- **Efisiensi Pencarian:** Biaya optimal `{res['astar_cost']:.4f}` · Ekspansi simpul A\\* `{res['astar_expanded']}` vs UCS `{res['ucs_expanded']}` (**Hemat {res['savings_pct']:.1f}%**) · Blokade aktif: `{len(ctx['blocked'])}`\n"
                f"- **Ruas Jalan Dilalui:** {streets}"
            )
            rows = [
                ["UCS (Dijkstra OSM Riil)", res["ucs_cost"], res["ucs_expanded"], res["ucs_time_ms"]],
                ["A* Search (Haversine Admissible)", res["astar_cost"], res["astar_expanded"], res["astar_time_ms"]],
            ]
            return {
                "ok": True,
                "astar_cost": float(res["astar_cost"]),
                "ucs_cost": float(res["ucs_cost"]),
                "map_html": map_html,
                "summary_md": summary_md,
                "comparison_rows": rows,
            }
        except Exception as exc:
            return {"ok": False, "map_html": render_real_leaflet_map(), "summary_md": f"Kesalahan rute OSM: {exc}", "comparison_rows": []}

    def run_osm_gps_route(
        self,
        origin_preset: str,
        origin_lat: float,
        origin_lon: float,
        target_shelter_id: str,
        congestion_factor: float,
        block_zone: bool,
        blocked_lat: Optional[float],
        blocked_lon: Optional[float],
        blocked_radius_m: float,
        free_address_query: str = "",
    ) -> Dict[str, Any]:
        """Compute real OSM street route honoring free address/GPS search + live SQLite blockades."""
        ctx = self._live_spatial_context()
        try:
            preset_map = {loc.id: (loc.lat, loc.lon, loc.name) for loc in DANGER_POINTS}
            origin_label = origin_preset
            if free_address_query and free_address_query.strip():
                geo = resolve_banda_aceh_location(free_address_query.strip(), allow_network=True)
                if not geo.get("ok"):
                    return {
                        "ok": False,
                        "map_svg": render_osm_map_svg(),
                        "map_html": render_real_leaflet_map(shelters=ctx["shelters"], hazard_demands=ctx["demands"], blocked_zones=ctx["blocked"]),
                        "summary_md": f"**Alamat/Koordinat Tidak Valid:** {geo.get('error')}",
                        "alternatives": [],
                    }
                lat, lon = float(geo["lat"]), float(geo["lon"])
                origin_label = str(geo["display_name"])
            elif origin_preset in preset_map:
                lat, lon, origin_label = preset_map[origin_preset]
            else:
                lat = float(origin_lat if origin_lat is not None else DANGER_POINTS[0].lat)
                lon = float(origin_lon if origin_lon is not None else DANGER_POINTS[0].lon)
                oob_msg = validate_banda_aceh_coords(lat, lon)
                if oob_msg is not None:
                    return {
                        "ok": False,
                        "map_svg": render_osm_map_svg(),
                        "map_html": render_real_leaflet_map(shelters=ctx["shelters"], hazard_demands=ctx["demands"], blocked_zones=ctx["blocked"]),
                        "summary_md": oob_msg,
                        "alternatives": [],
                    }
                origin_label = f"GPS ({lat:.5f}, {lon:.5f})"

            target = None if (not target_shelter_id or target_shelter_id == "Otomatis Terdekat") else target_shelter_id
            combined_blocked_tuples = list(ctx["blocked_tuples"])
            combined_blocked_dicts = list(ctx["blocked"])
            rad = float(blocked_radius_m) if blocked_radius_m is not None else 250.0
            cong = float(congestion_factor) if congestion_factor is not None else 1.2
            if block_zone and blocked_lat is not None and blocked_lon is not None:
                combined_blocked_tuples.append((float(blocked_lat), float(blocked_lon), rad))
                combined_blocked_dicts.append(
                    {"label": "Blokade Simulasi", "lat": float(blocked_lat), "lon": float(blocked_lon), "radius_m": rad, "reason": "Simulasi Peta"}
                )

            graph = get_cached_banda_aceh_graph()
            res = route_from_coordinates(
                origin_lat=lat,
                origin_lon=lon,
                target_shelter_id=target,
                blocked_zones=combined_blocked_tuples or None,
                congestion_factor=cong,
                graph=graph,
                shelters=ctx["open_shelter_locs"] if target is None else None,
            )
            if not res.get("ok"):
                return {
                    "ok": False,
                    "map_svg": render_osm_map_svg(origin_coord=(lat, lon), blocked_coord=combined_blocked_tuples[0] if combined_blocked_tuples else None),
                    "map_html": render_real_leaflet_map(
                        shelters=ctx["shelters"],
                        hazard_demands=ctx["demands"],
                        blocked_zones=combined_blocked_dicts,
                        origin_pin=(lat, lon, origin_label),
                    ),
                    "summary_md": f"**Tidak ada rute ditemukan:** {res.get('message', 'Gagal merutekan koordinat.')}",
                    "alternatives": [],
                }

            chosen_shelter_id = res.get("target_shelter", "")
            map_svg = render_osm_map_svg(
                osm_polyline=res.get("polyline"),
                origin_coord=(lat, lon),
                target_shelter_id=chosen_shelter_id,
                blocked_coord=combined_blocked_tuples[0] if combined_blocked_tuples else None,
            )
            map_html = render_real_leaflet_map(
                shelters=ctx["shelters"],
                hazard_demands=ctx["demands"],
                blocked_zones=combined_blocked_dicts,
                routes=[
                    {
                        "label": f"{origin_label} → {chosen_shelter_id} ({res['distance_km']} km, {res['drive_time_min']} mnt)",
                        "color": "#4FB3DA",
                        "polyline": res.get("polyline") or (),
                    }
                ],
                origin_pin=(lat, lon, origin_label),
            )
            streets = ", ".join(res.get("street_names") or ["Jalan Lokal Banda Aceh"])
            summary_md = (
                f"### Navigasi Jalan Raya Nyata (OpenStreetMap)\n"
                f"- **Titik Asal:** {origin_label} (`{lat:.5f}, {lon:.5f}`)\n"
                f"- **Tujuan Shelter:** `{chosen_shelter_id}` — {res['target_shelter_name']}\n"
                f"- **Jarak Jalan Nyata:** `{res['distance_km']:.3f} km` · Blokade Jalan Dihindari: `{len(combined_blocked_dicts)}` zona\n"
                f"- **Estimasi Waktu:** Berkendara `{res['drive_time_min']:.2f} mnt` · Jalan Kaki `{res['walk_time_min']:.2f} mnt`\n"
                f"- **Koridor Jalan:** {streets}"
            )
            alt_rows = [
                [humanize_shelter_id(a["shelter_id"]), a["distance_km"], a["drive_time_min"], a["walk_time_min"]]
                for a in res.get("alternatives") or []
            ]
            return {"ok": True, "lat": lat, "lon": lon, "map_svg": map_svg, "map_html": map_html, "summary_md": summary_md, "alternatives": alt_rows}
        except Exception as exc:
            return {"ok": False, "map_svg": render_osm_map_svg(), "map_html": render_real_leaflet_map(), "summary_md": f"Kesalahan pemetaan OSM: {exc}", "alternatives": []}

    def run_ga_optimization(
        self,
        num_trucks: int = 5,
        truck_capacity: int = 600,
        pop_size: int = 50,
        generations: int = 50,
        mutation_rate: float = 0.1,
        seed: int = 42,
        sync_live_db: bool = True,
    ) -> Dict[str, Any]:
        """Run GA fleet optimizer against live SQLite capacities/demands/blockades & plot truck corridors."""
        ctx = self._live_spatial_context()
        try:
            n_trucks = int(num_trucks if num_trucks is not None else 5)
            cap = int(truck_capacity if truck_capacity is not None else 600)
            pop = int(pop_size if pop_size is not None else 50)
            gen = int(generations if generations is not None else 50)
            mut = float(mutation_rate if mutation_rate is not None else 0.1)
            random.seed(int(seed if seed is not None else 42))
            np.random.seed(int(seed if seed is not None else 42))
            live_matrix = build_live_matrix_data(self.db, MATRIX_CACHE) if sync_live_db else None
            unreachable: List[Dict[str, Any]] = []
            if live_matrix is not None:
                from src.mcp_server import _split_unreachable_zones

                live_matrix, unreachable = _split_unreachable_zones(live_matrix)
                if not live_matrix["danger_ids"]:
                    raise ValueError("Seluruh titik bahaya terisolasi blokade jalan; buka blokade terlebih dahulu.")
            settings = GASettings(num_trucks=n_trucks, truck_capacity=cap, pop_size=pop, generations=gen, mutation_rate=mut)
            solver = TsunamiVRPGeneticAlgorithm(str(MATRIX_CACHE), settings, matrix_data=live_matrix)
            evo = solver.evolve()
            summary = solver.summarize_plan(evo["best_chromosome"])

            map_routes: List[Dict[str, Any]] = []
            try:
                routed_bundle = compute_ga_routes_for_map(
                    num_trucks=n_trucks, truck_capacity=cap, seed=int(seed if seed is not None else 42),
                    matrix_data=live_matrix, blocked_zones=ctx["blocked_tuples"] or None,
                )
                for idx, tr in enumerate(routed_bundle.get("truck_routes") or ()):
                    color = _TRUCK_CORRIDOR_COLORS[idx % len(_TRUCK_CORRIDOR_COLORS)]
                    for leg in tr.get("legs") or ():
                        map_routes.append({
                            "label": f"{humanize_truck_label(tr['truck_id'])}: {humanize_danger_id(leg['danger_zone'])} → {humanize_shelter_id(leg['shelter_id'])} ({leg.get('distance_km', '?')} km)",
                            "color": color, "polyline": leg.get("polyline") or (),
                        })
            except Exception:
                map_routes = []

            map_html = render_real_leaflet_map(
                shelters=ctx["shelters"], hazard_demands=ctx["demands"], blocked_zones=ctx["blocked"], routes=map_routes,
            )
            fig = build_ga_convergence_figure(evo["history"])

            rows = [
                [
                    humanize_truck_label(truck_id),
                    ", ".join(humanize_danger_id(d) for d in info["danger_zones"]),
                    humanize_shelter_id(info["shelter"]),
                    int(info["total_demand"]),
                    round(float(info["total_time_min"]), 2),
                ]
                for truck_id, info in summary["plan"].items()
            ]
            status_txt = "100% LAYAK" if summary["is_feasible"] else f"PENALTI {summary['total_penalty']:.1f}"
            total_dem = sum(solver.demands)
            summary_md = (
                f"### Hasil Optimasi Penugasan Armada (`{'Live SQLite' if sync_live_db else 'Baseline'}`)\n"
                f"- **Status:** `{status_txt}` | **Total Pengungsi Aktif:** `{total_dem:,} jiwa` | **Blokade Jalan:** `{len(ctx['blocked'])} zona`\n"
                f"- **Waktu Maksimum Evakuasi:** `{summary['max_time_min']:.2f} menit` (Batas tsunami: `20.0 menit`)\n"
                f"- **Total Akumulasi Waktu:** `{summary['total_time_min']:.2f} menit` · **Koridor Peta Dirender:** `{len(map_routes)} rute jalan`"
            )
            if unreachable:
                summary_md += "\n- **Perlu Tindakan Manual:** " + ", ".join(
                    f"{humanize_danger_id(z['danger_point'])} ({z['evacuee_estimate']:,} jiwa) terisolasi blokade"
                    for z in unreachable
                )
            return {
                "ok": True,
                "summary": summary,
                "summary_md": summary_md,
                "plan_rows": rows,
                "figure": fig,
                "map_html": map_html,
            }
        except Exception as exc:
            return {"ok": False, "summary": {}, "summary_md": f"Optimasi gagal: {exc}", "plan_rows": [], "figure": None, "map_html": render_real_leaflet_map()}
