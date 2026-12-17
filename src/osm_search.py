"""Real-world UCS vs A* (heapq) pathfinding over the 25,497-node Banda Aceh OSM road graph."""

from __future__ import annotations

import heapq
import time
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

import networkx as nx
import osmnx as ox

from src.data_loader import SHELTERS, Location, _best_edge, haversine_m
from src.osm_router import (
    _copy_with_blocked_zones,
    _extract_polyline_and_streets,
    get_cached_banda_aceh_graph,
)


def _edge_cost_and_metrics(
    graph: nx.MultiDiGraph,
    u: int,
    v: int,
    congestion_factor: float,
) -> Tuple[float, float, float]:
    """Return (admissible_cost >= dist_km, dist_km, travel_min) for edge (u, v)."""
    ed = _best_edge(graph, u, v)
    length_m = max(0.0, float(ed.get("length", 0.0)))
    dist_km = length_m / 1000.0
    base_time_s = float(ed.get("travel_time", length_m / 8.333))

    # Northern coastal corridor exposure penalty (>= 0 so cost >= dist_km always holds)
    mid_lat = 0.5 * (float(graph.nodes[u]["y"]) + float(graph.nodes[v]["y"]))
    coastal_risk = 0.25 if mid_lat >= 5.556 else (0.10 if mid_lat >= 5.545 else 0.0)
    effective_congestion = max(1.0, float(congestion_factor))
    cost = dist_km * (1.0 + coastal_risk) * effective_congestion
    drive_min = (base_time_s * effective_congestion) / 60.0
    return cost, dist_km, drive_min


def _haversine_km_to_nearest_shelter(
    graph: nx.MultiDiGraph,
    node_id: int,
    shelter_coords: Sequence[Tuple[float, float]],
) -> float:
    lat = float(graph.nodes[node_id]["y"])
    lon = float(graph.nodes[node_id]["x"])
    return min(haversine_m(lat, lon, s_lat, s_lon) / 1000.0 for s_lat, s_lon in shelter_coords)


def _run_osm_heapq_search(
    graph: nx.MultiDiGraph,
    start_node: int,
    goal_map: Dict[int, Location],
    shelter_coords: Sequence[Tuple[float, float]],
    *,
    use_heuristic: bool,
    congestion_factor: float,
) -> Dict[str, Any]:
    """Shared priority-queue UCS / A* search on the real Banda Aceh OSM MultiDiGraph."""
    t0 = time.perf_counter()
    if start_node in goal_map:
        sh = goal_map[start_node]
        return {
            "found": True,
            "target_shelter": sh.id,
            "target_shelter_name": sh.name,
            "node_path": [start_node],
            "total_cost": 0.0,
            "distance_km": 0.0,
            "drive_time_min": 0.0,
            "nodes_expanded": 0,
            "execution_time_ms": round((time.perf_counter() - t0) * 1000.0, 3),
        }

    counter = 0
    h0 = _haversine_km_to_nearest_shelter(graph, start_node, shelter_coords) if use_heuristic else 0.0
    frontier: List[Tuple[float, float, int, int, float, float]] = [
        (h0, 0.0, counter, start_node, 0.0, 0.0)
    ]
    best_g: Dict[int, float] = {start_node: 0.0}
    parent: Dict[int, Optional[int]] = {start_node: None}
    closed: Set[int] = set()
    expanded = 0

    while frontier:
        _, g_cost, _, u, dist_km, time_min = heapq.heappop(frontier)
        if u in closed:
            continue
        closed.add(u)
        expanded += 1

        if u in goal_map:
            sh = goal_map[u]
            path: List[int] = []
            cur: Optional[int] = u
            while cur is not None:
                path.append(cur)
                cur = parent[cur]
            path.reverse()
            return {
                "found": True,
                "target_shelter": sh.id,
                "target_shelter_name": sh.name,
                "node_path": path,
                "total_cost": float(g_cost),
                "distance_km": round(float(dist_km), 3),
                "drive_time_min": round(float(time_min), 2),
                "nodes_expanded": expanded,
                "execution_time_ms": round((time.perf_counter() - t0) * 1000.0, 3),
            }

        for v in graph.successors(u):
            if v in closed:
                continue
            step_cost, step_km, step_min = _edge_cost_and_metrics(graph, u, v, congestion_factor)
            new_g = g_cost + step_cost
            if new_g + 1e-12 < best_g.get(v, float("inf")):
                best_g[v] = new_g
                parent[v] = u
                h_val = (
                    _haversine_km_to_nearest_shelter(graph, v, shelter_coords)
                    if use_heuristic
                    else 0.0
                )
                counter += 1
                heapq.heappush(frontier, (new_g + h_val, new_g, counter, v, dist_km + step_km, time_min + step_min))

    return {
        "found": False,
        "target_shelter": None,
        "target_shelter_name": None,
        "node_path": [],
        "total_cost": float("inf"),
        "distance_km": 0.0,
        "drive_time_min": 0.0,
        "nodes_expanded": expanded,
        "execution_time_ms": round((time.perf_counter() - t0) * 1000.0, 3),
    }


def compare_osm_ucs_astar(
    origin_lat: float,
    origin_lon: float,
    *,
    blocked_zones: Optional[Sequence[Tuple[float, float, float]]] = None,
    congestion_factor: float = 1.0,
    open_shelters: Optional[Sequence[Location]] = None,
    graph: Optional[nx.MultiDiGraph] = None,
) -> Dict[str, Any]:
    """Compare heapq UCS vs A* Haversine on the real Banda Aceh OSM road graph."""
    active_shelters = tuple(open_shelters) if open_shelters is not None else SHELTERS
    if not active_shelters:
        return {"ok": False, "error": "Tidak ada shelter terbuka untuk tujuan evakuasi."}

    base_graph = graph if graph is not None else get_cached_banda_aceh_graph()
    work_graph = _copy_with_blocked_zones(base_graph, blocked_zones)

    query_lons = [float(origin_lon), *[s.lon for s in active_shelters]]
    query_lats = [float(origin_lat), *[s.lat for s in active_shelters]]
    snapped = ox.nearest_nodes(work_graph, X=query_lons, Y=query_lats)
    origin_node = int(snapped[0])

    goal_map: Dict[int, Location] = {}
    shelter_coords: List[Tuple[float, float]] = []
    for sh, sh_node in zip(active_shelters, snapped[1:]):
        nid = int(sh_node)
        goal_map[nid] = sh
        shelter_coords.append((float(work_graph.nodes[nid]["y"]), float(work_graph.nodes[nid]["x"])))

    ucs_res = _run_osm_heapq_search(
        work_graph,
        origin_node,
        goal_map,
        shelter_coords,
        use_heuristic=False,
        congestion_factor=congestion_factor,
    )
    astar_res = _run_osm_heapq_search(
        work_graph,
        origin_node,
        goal_map,
        shelter_coords,
        use_heuristic=True,
        congestion_factor=congestion_factor,
    )

    if not astar_res["found"]:
        return {
            "ok": False,
            "error": "Tidak ditemukan jalur terbuka menuju shelter aman dari koordinat tersebut.",
            "ucs_expanded": ucs_res["nodes_expanded"],
            "astar_expanded": astar_res["nodes_expanded"],
        }

    polyline, street_names = _extract_polyline_and_streets(work_graph, astar_res["node_path"])
    ucs_exp = int(ucs_res["nodes_expanded"])
    ast_exp = int(astar_res["nodes_expanded"])
    savings_pct = ((ucs_exp - ast_exp) / ucs_exp * 100.0) if ucs_exp > 0 else 0.0

    return {
        "ok": True,
        "origin_lat": round(float(origin_lat), 6),
        "origin_lon": round(float(origin_lon), 6),
        "target_shelter": astar_res["target_shelter"],
        "target_shelter_name": astar_res["target_shelter_name"],
        "distance_km": astar_res["distance_km"],
        "drive_time_min": astar_res["drive_time_min"],
        "walk_time_min": round((astar_res["distance_km"] / 4.5) * 60.0, 2),
        "ucs_cost": round(float(ucs_res["total_cost"]), 4),
        "astar_cost": round(float(astar_res["total_cost"]), 4),
        "ucs_expanded": ucs_exp,
        "astar_expanded": ast_exp,
        "ucs_time_ms": ucs_res["execution_time_ms"],
        "astar_time_ms": astar_res["execution_time_ms"],
        "savings_pct": round(savings_pct, 1),
        "is_identical_cost": abs(ucs_res["total_cost"] - astar_res["total_cost"]) < 1e-4,
        "street_names": street_names[:14],
        "polyline": polyline,
        "osm_node_count": work_graph.number_of_nodes(),
        "osm_edge_count": work_graph.number_of_edges(),
    }
