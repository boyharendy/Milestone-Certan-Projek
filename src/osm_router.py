"""Real OpenStreetMap road routing & GA route geometry extractor for Banda Aceh."""

from __future__ import annotations

import math
import threading
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

import networkx as nx
import osmnx as ox

from src.data_loader import (
    DANGER_POINTS,
    GRAPH_CACHE,
    MATRIX_CACHE,
    SHELTERS,
    Location,
    _best_edge,
    haversine_m,
)
from src.ga_solver import GASettings, TsunamiVRPGeneticAlgorithm

_GRAPH_SINGLETON: Optional[nx.MultiDiGraph] = None
_GRAPH_LOCK = threading.Lock()


def get_cached_banda_aceh_graph(graph_path: Path = GRAPH_CACHE) -> nx.MultiDiGraph:
    """Load the cached Banda Aceh OSM MultiDiGraph once per process (thread-safe with warmup)."""
    global _GRAPH_SINGLETON
    if _GRAPH_SINGLETON is None:
        with _GRAPH_LOCK:
            if _GRAPH_SINGLETON is None:
                _GRAPH_SINGLETON = ox.load_graphml(graph_path)
    return _GRAPH_SINGLETON


def _copy_with_blocked_zones(
    graph: nx.MultiDiGraph,
    blocked_zones: Optional[Sequence[Tuple[float, float, float]]],
) -> nx.MultiDiGraph:
    if not blocked_zones:
        return graph
    work = graph.copy()
    to_remove = []
    for u, v, k, data in work.edges(keys=True, data=True):
        mid_lat = 0.5 * (work.nodes[u]["y"] + work.nodes[v]["y"])
        mid_lon = 0.5 * (work.nodes[u]["x"] + work.nodes[v]["x"])
        for z_lat, z_lon, radius_m in blocked_zones:
            if haversine_m(mid_lat, mid_lon, z_lat, z_lon) <= float(radius_m):
                to_remove.append((u, v, k))
                break
    work.remove_edges_from(to_remove)
    return work


def _extract_polyline_and_streets(
    graph: nx.MultiDiGraph,
    node_path: Sequence[int],
) -> Tuple[List[Tuple[float, float]], List[str]]:
    polyline: List[Tuple[float, float]] = []
    streets: List[str] = []
    seen_streets = set()

    for u, v in zip(node_path[:-1], node_path[1:]):
        edge_data = _best_edge(graph, u, v)
        geom = edge_data.get("geometry")
        if geom is not None:
            pts = [(round(float(lat), 6), round(float(lon), 6)) for lon, lat in geom.coords]
        else:
            pts = [
                (round(float(graph.nodes[u]["y"]), 6), round(float(graph.nodes[u]["x"]), 6)),
                (round(float(graph.nodes[v]["y"]), 6), round(float(graph.nodes[v]["x"]), 6)),
            ]
        for pt in pts:
            if not polyline or polyline[-1] != pt:
                polyline.append(pt)

        raw_name = edge_data.get("name")
        names: Iterable[str] = raw_name if isinstance(raw_name, list) else ([raw_name] if raw_name else [])
        for nm in names:
            clean_nm = str(nm).strip()
            if clean_nm and clean_nm not in seen_streets:
                seen_streets.add(clean_nm)
                streets.append(clean_nm)

    return polyline, streets


def _path_metrics(
    graph: nx.MultiDiGraph,
    src_node: int,
    dst_node: int,
    congestion_factor: float,
    walking_speed_kmh: float,
) -> Optional[Dict[str, Any]]:
    try:
        node_path = nx.shortest_path(graph, src_node, dst_node, weight="travel_time")
    except (nx.NetworkXNoPath, nx.NodeNotFound):
        return None

    dist_m = 0.0
    base_time_s = 0.0
    for u, v in zip(node_path[:-1], node_path[1:]):
        ed = _best_edge(graph, u, v)
        length = float(ed.get("length", 0.0))
        t_s = float(ed.get("travel_time", length / 8.333))
        dist_m += length
        base_time_s += t_s

    dist_km = round(dist_m / 1000.0, 3)
    drive_min = round((base_time_s * float(congestion_factor)) / 60.0, 2)
    walk_min = round((dist_km / max(1.0, float(walking_speed_kmh))) * 60.0, 2)
    polyline, streets = _extract_polyline_and_streets(graph, node_path)
    return {
        "node_path": node_path,
        "distance_km": dist_km,
        "drive_time_min": drive_min,
        "walk_time_min": walk_min,
        "polyline": polyline,
        "street_names": streets,
    }


def route_from_coordinates(
    origin_lat: float,
    origin_lon: float,
    target_shelter_id: Optional[str] = None,
    blocked_zones: Optional[Sequence[Tuple[float, float, float]]] = None,
    congestion_factor: float = 1.0,
    walking_speed_kmh: float = 4.5,
    graph: Optional[nx.MultiDiGraph] = None,
    shelters: Optional[Sequence[Location]] = None,
) -> Dict[str, Any]:
    """Compute curved real-road evacuation route(s) from arbitrary GPS coordinates."""
    if congestion_factor < 1.0:
        raise ValueError("congestion_factor minimal 1.0.")

    base_graph = graph if graph is not None else get_cached_banda_aceh_graph()
    work_graph = _copy_with_blocked_zones(base_graph, blocked_zones)
    active_shelters = tuple(shelters) if shelters is not None else SHELTERS

    shelter_by_id = {s.id: s for s in active_shelters}
    if target_shelter_id is not None and target_shelter_id not in shelter_by_id:
        return {
            "ok": False,
            "error_code": "SHELTER_NOT_FOUND",
            "message": f"Shelter '{target_shelter_id}' tidak terdaftar.",
            "valid_options": list(shelter_by_id.keys()),
        }

    query_lons = [origin_lon, *[s.lon for s in active_shelters]]
    query_lats = [origin_lat, *[s.lat for s in active_shelters]]
    snapped_nodes, snap_dists = ox.nearest_nodes(work_graph, X=query_lons, Y=query_lats, return_dist=True)
    origin_node = int(snapped_nodes[0])
    origin_snap_m = round(float(snap_dists[0]), 1)
    shelter_nodes = [int(n) for n in snapped_nodes[1:]]

    candidates: List[Dict[str, Any]] = []
    for sh, sh_node in zip(active_shelters, shelter_nodes):
        metrics = _path_metrics(work_graph, origin_node, sh_node, congestion_factor, walking_speed_kmh)
        if metrics is None:
            continue
        candidates.append(
            {
                "shelter_id": sh.id,
                "shelter_name": sh.name,
                "shelter_lat": sh.lat,
                "shelter_lon": sh.lon,
                "capacity": sh.quantity,
                **metrics,
            }
        )

    if not candidates:
        return {
            "ok": False,
            "error_code": "NO_ROUTE_FOUND",
            "message": "Tidak ada jalur jalan yang terbuka menuju shelter aman dari koordinat tersebut.",
            "origin": {"lat": origin_lat, "lon": origin_lon, "snap_m": origin_snap_m},
        }

    candidates.sort(key=lambda c: c["drive_time_min"])
    if target_shelter_id is not None:
        chosen = next((c for c in candidates if c["shelter_id"] == target_shelter_id), None)
        if chosen is None:
            return {
                "ok": False,
                "error_code": "SHELTER_UNREACHABLE",
                "message": f"Jalur menuju '{target_shelter_id}' terputus oleh blokade zona bahaya.",
                "alternatives": [
                    {k: v for k, v in c.items() if k not in {"node_path", "polyline"}}
                    for c in candidates[:3]
                ],
            }
    else:
        chosen = candidates[0]

    alternatives = [
        {
            "shelter_id": c["shelter_id"],
            "shelter_name": c["shelter_name"],
            "distance_km": c["distance_km"],
            "drive_time_min": c["drive_time_min"],
            "walk_time_min": c["walk_time_min"],
            "capacity": c["capacity"],
        }
        for c in candidates[:3]
    ]

    return {
        "ok": True,
        "origin": {
            "lat": round(float(origin_lat), 6),
            "lon": round(float(origin_lon), 6),
            "nearest_osm_node": origin_node,
            "snap_distance_m": origin_snap_m,
        },
        "target_shelter": chosen["shelter_id"],
        "target_shelter_name": chosen["shelter_name"],
        "distance_km": chosen["distance_km"],
        "drive_time_min": chosen["drive_time_min"],
        "walk_time_min": chosen["walk_time_min"],
        "street_names": chosen["street_names"][:10],
        "polyline": chosen["polyline"],
        "alternatives": alternatives,
    }


def build_live_matrix_data(
    db: Any,
    matrix_path: Path = MATRIX_CACHE,
    *,
    graph: Optional[nx.MultiDiGraph] = None,
    congestion_factor: float = 1.0,
) -> Dict[str, Any]:
    """Build live GA matrix reflecting SQLite shelter capacities, evacuee counts, and blocked roads."""
    import json

    base = json.loads(Path(matrix_path).read_text(encoding="utf-8"))
    shelters_db = {s["shelter_id"]: s for s in db.list_shelters()}
    demands_db = {d["danger_point"]: d for d in db.list_hazard_demands()}
    blocked_rows = db.list_blocked_zones(active_only=True)

    danger_ids = list(base["danger_ids"])
    shelter_ids = list(base["shelter_ids"])
    live_demands = [
        int(demands_db[did]["evacuee_estimate"]) if did in demands_db else int(base["demands"][idx])
        for idx, did in enumerate(danger_ids)
    ]
    live_capacities = [
        (
            max(0, int(shelters_db[sid]["remaining_capacity"]))
            if shelters_db[sid]["status"] == "OPEN"
            else 0
        )
        if sid in shelters_db
        else int(base["capacities"][idx])
        for idx, sid in enumerate(shelter_ids)
    ]

    if not blocked_rows and float(congestion_factor) <= 1.0 + 1e-6:
        return {
            **base,
            "danger_ids": danger_ids,
            "shelter_ids": shelter_ids,
            "demands": live_demands,
            "capacities": live_capacities,
            "active_blocked_zones": 0,
        }

    zones = [(float(b["lat"]), float(b["lon"]), float(b["radius_m"])) for b in blocked_rows]
    base_graph = graph if graph is not None else get_cached_banda_aceh_graph()
    work_graph = _copy_with_blocked_zones(base_graph, zones)
    danger_map = {loc.id: loc for loc in (*DANGER_POINTS,)}
    shelter_map = {loc.id: loc for loc in (*SHELTERS,)}

    d_coords = [
        (float(demands_db[did]["lat"]), float(demands_db[did]["lon"]))
        if did in demands_db
        else (danger_map[did].lat, danger_map[did].lon)
        for did in danger_ids
    ]
    s_coords = [
        (float(shelters_db[sid]["lat"]), float(shelters_db[sid]["lon"]))
        if sid in shelters_db
        else (shelter_map[sid].lat, shelter_map[sid].lon)
        for sid in shelter_ids
    ]
    all_lons = [c[1] for c in d_coords] + [c[1] for c in s_coords]
    all_lats = [c[0] for c in d_coords] + [c[0] for c in s_coords]
    snapped = ox.nearest_nodes(work_graph, X=all_lons, Y=all_lats)
    d_nodes = [int(n) for n in snapped[: len(danger_ids)]]
    s_nodes = [int(n) for n in snapped[len(danger_ids) :]]

    time_matrix: List[List[Optional[float]]] = []
    dist_matrix: List[List[Optional[float]]] = []
    scale = max(1.0, float(congestion_factor))

    for dn in d_nodes:
        time_dists = nx.single_source_dijkstra_path_length(work_graph, dn, weight="travel_time")
        len_dists = nx.single_source_dijkstra_path_length(work_graph, dn, weight="length")
        t_row: List[Optional[float]] = []
        d_row: List[Optional[float]] = []
        for sn in s_nodes:
            if sn in time_dists:
                t_row.append(round((float(time_dists[sn]) * scale) / 60.0, 2))
                d_row.append(round(float(len_dists.get(sn, 0.0)), 1))
            else:
                t_row.append(None)
                d_row.append(None)
        time_matrix.append(t_row)
        dist_matrix.append(d_row)

    return {
        "source": "osm_live",
        "danger_ids": danger_ids,
        "shelter_ids": shelter_ids,
        "time_min": time_matrix,
        "distance_m": dist_matrix,
        "demands": live_demands,
        "capacities": live_capacities,
        "active_blocked_zones": len(blocked_rows),
    }


def compute_ga_routes_for_map(
    num_trucks: int = 5,
    truck_capacity: int = 600,
    seed: int = 42,
    graph: Optional[nx.MultiDiGraph] = None,
    matrix_path: Path = MATRIX_CACHE,
    *,
    matrix_data: Optional[Dict[str, Any]] = None,
    blocked_zones: Optional[Sequence[Tuple[float, float, float]]] = None,
) -> Dict[str, Any]:
    """Run GA allocation and resolve real curved OSM road polylines for each assigned truck."""
    import random
    import numpy as np
    from src.data_loader import DANGER_POINTS

    random.seed(seed)
    np.random.seed(seed)
    settings = GASettings(num_trucks=num_trucks, truck_capacity=truck_capacity, pop_size=50, generations=50)
    solver = TsunamiVRPGeneticAlgorithm(str(matrix_path), settings, matrix_data=matrix_data)
    evo = solver.evolve()
    summary = solver.summarize_plan(evo["best_chromosome"])

    base_graph = graph if graph is not None else get_cached_banda_aceh_graph()
    work_graph = _copy_with_blocked_zones(base_graph, blocked_zones) if blocked_zones else base_graph
    loc_map = {loc.id: loc for loc in (*DANGER_POINTS, *SHELTERS)}

    truck_routes: List[Dict[str, Any]] = []
    for truck_id, details in summary["plan"].items():
        shelter_id = details["shelter"]
        sh_loc = loc_map[shelter_id]
        legs = []
        for dz_id in details["danger_zones"]:
            dz_loc = loc_map[dz_id]
            routed = route_from_coordinates(
                origin_lat=dz_loc.lat,
                origin_lon=dz_loc.lon,
                target_shelter_id=shelter_id,
                graph=work_graph,
            )
            legs.append(
                {
                    "danger_zone": dz_id,
                    "shelter_id": shelter_id,
                    "distance_km": routed.get("distance_km"),
                    "drive_time_min": routed.get("drive_time_min"),
                    "polyline": routed.get("polyline", [(dz_loc.lat, dz_loc.lon), (sh_loc.lat, sh_loc.lon)]),
                }
            )
        truck_routes.append({"truck_id": truck_id, **details, "legs": legs})

    return {**summary, "history": evo["history"], "truck_routes": truck_routes}
