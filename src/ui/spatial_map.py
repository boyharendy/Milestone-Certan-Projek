"""Interactive Glassmorphism SVG spatial maps for Banda Aceh evacuation graphs and OSM routes."""

from __future__ import annotations

import html
import math
from typing import Any, Dict, List, Optional, Sequence, Tuple

from src.data_loader import DANGER_POINTS, GRAPH_CACHE, SHELTERS, _best_edge
from src.graph_model import build_banda_aceh_graph

_OSM_EDGE_CACHE: Optional[List[Tuple[float, float, float, float]]] = None


def _friendly_label(raw_id: str) -> str:
    return raw_id.replace("_", " ")


def render_banda_aceh_map_svg(
    highlight_path: Optional[Sequence[str]] = None,
    blocked_edges: Optional[Sequence[str]] = None,
    comparison_path: Optional[Sequence[str]] = None,
) -> str:
    """Render the 15-node Banda Aceh emergency graph cleanly in Sky Glassmorphism SVG."""
    graph = build_banda_aceh_graph()
    width, height = 780, 460
    pad_x, pad_y = 66, 44

    xs = [n.x for n in graph.nodes.values()]
    ys = [n.y for n in graph.nodes.values()]
    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)

    def _px(x: float, y: float) -> Tuple[float, float]:
        nx = (x - min_x) / max(1e-6, max_x - min_x)
        ny = (y - min_y) / max(1e-6, max_y - min_y)
        sx = pad_x + nx * (width - 2 * pad_x)
        sy = height - pad_y - ny * (height - 2 * pad_y)
        return round(sx, 1), round(sy, 1)

    blocked_pairs = set()
    for raw in blocked_edges or ():
        if "-" in raw:
            a, b = (p.strip() for p in raw.split("-", 1))
            blocked_pairs.add((a, b))
            blocked_pairs.add((b, a))

    highlight_pairs = set()
    if highlight_path and len(highlight_path) >= 2:
        for u, v in zip(highlight_path[:-1], highlight_path[1:]):
            highlight_pairs.add((u, v))
            highlight_pairs.add((v, u))

    lines_svg: List[str] = []
    drawn = set()
    for origin, edges in graph.adjacency.items():
        for edge in edges:
            key = tuple(sorted((origin, edge.destination)))
            if key in drawn:
                continue
            drawn.add(key)
            n1, n2 = graph.nodes[origin], graph.nodes[edge.destination]
            x1, y1 = _px(n1.x, n1.y)
            x2, y2 = _px(n2.x, n2.y)
            is_blocked = (origin, edge.destination) in blocked_pairs
            is_active = (origin, edge.destination) in highlight_pairs
            title = html.escape(
                f"{_friendly_label(origin)} ↔ {_friendly_label(edge.destination)} | "
                f"Jarak {edge.distance_km:.2f} km | Risiko {edge.risk_factor:.2f} | "
                f"Kepadatan {edge.congestion_factor:.2f} | Biaya {edge.cost:.2f}"
            )
            if is_blocked:
                lines_svg.append(
                    f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" '
                    f'stroke="#F87171" stroke-width="2.6" stroke-dasharray="6 4" opacity="0.9">'
                    f"<title>DIBLOKIR: {title}</title></line>"
                )
            elif is_active:
                lines_svg.append(
                    f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" '
                    f'stroke="#4FB3DA" stroke-width="4.5" stroke-linecap="round" opacity="0.98">'
                    f"<title>RUTE OPTIMAL: {title}</title></line>"
                )
            else:
                lines_svg.append(
                    f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" '
                    f'stroke="#1786B4" stroke-width="1.7" opacity="0.45">'
                    f"<title>{title}</title></line>"
                )

    poly_svg = ""
    if highlight_path and len(highlight_path) >= 2:
        pts = " ".join(f"{_px(graph.nodes[nid].x, graph.nodes[nid].y)[0]},{_px(graph.nodes[nid].x, graph.nodes[nid].y)[1]}" for nid in highlight_path if nid in graph.nodes)
        poly_svg = (
            f'<polyline points="{pts}" fill="none" stroke="#98D5EE" stroke-width="2.2" '
            f'stroke-dasharray="7 5" opacity="0.95" />'
        )
    elif comparison_path and len(comparison_path) >= 2:
        pts = " ".join(f"{_px(graph.nodes[nid].x, graph.nodes[nid].y)[0]},{_px(graph.nodes[nid].x, graph.nodes[nid].y)[1]}" for nid in comparison_path if nid in graph.nodes)
        poly_svg = f'<polyline points="{pts}" fill="none" stroke="#4FB3DA" stroke-width="2.2" opacity="0.85" />'

    nodes_svg: List[str] = []
    active_nodes = set(highlight_path or ())
    for nid, node in graph.nodes.items():
        sx, sy = _px(node.x, node.y)
        is_start = bool(highlight_path) and nid == highlight_path[0]
        is_goal = bool(highlight_path) and nid == highlight_path[-1]
        if node.node_type == "hazard":
            fill = "#F87171"
            stroke = "#E1F2FA" if is_start else "#991B1B"
            r = 8.5 if is_start else 7.0
            dy = -12
        elif node.node_type == "shelter":
            fill = "#34D399"
            stroke = "#E1F2FA" if is_goal else "#065F46"
            r = 9.0 if is_goal else 7.5
            dy = 16
        else:
            fill = "#4FB3DA" if nid in active_nodes else "#98D5EE"
            stroke = "#04202E"
            r = 6.2 if nid in active_nodes else 5.0
            dy = -10

        tip = html.escape(f"{node.name} ({node.node_type})")
        lbl = html.escape(_friendly_label(nid))
        nodes_svg.append(
            f'<g><circle cx="{sx}" cy="{sy}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width="2">'
            f"<title>{tip}</title></circle>"
            f'<text x="{sx}" y="{sy + dy}" text-anchor="middle" fill="#E1F2FA" font-size="10.5" '
            f'font-weight="{"700" if nid in active_nodes else "500"}">{lbl}</text></g>'
        )

    return f"""
    <div class="svg-map-shell">
      <svg viewBox="0 0 {width} {height}" width="100%" height="auto" role="img" aria-label="Peta Jaringan Evakuasi Tsunami Banda Aceh">
        <defs>
          <linearGradient id="skyMapGrad" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0%" stop-color="#04202E"/>
            <stop offset="100%" stop-color="#0A3C55"/>
          </linearGradient>
        </defs>
        <rect x="0" y="0" width="{width}" height="{height}" rx="12" fill="url(#skyMapGrad)"/>
        {''.join(lines_svg)}
        {poly_svg}
        {''.join(nodes_svg)}
        <g transform="translate(14, {height - 28})">
          <circle cx="8" cy="8" r="5" fill="#F87171"/><text x="18" y="12" fill="#E1F2FA" font-size="10.5">Titik Bahaya</text>
          <circle cx="105" cy="8" r="5" fill="#98D5EE"/><text x="115" y="12" fill="#E1F2FA" font-size="10.5">Simpul Transit</text>
          <circle cx="215" cy="8" r="5" fill="#34D399"/><text x="225" y="12" fill="#E1F2FA" font-size="10.5">Shelter Aman</text>
          <line x1="315" y1="8" x2="340" y2="8" stroke="#4FB3DA" stroke-width="3.5"/><text x="346" y="12" fill="#E1F2FA" font-size="10.5">Rute Terpilih</text>
          <line x1="435" y1="8" x2="460" y2="8" stroke="#F87171" stroke-width="2.5" stroke-dasharray="5 3"/><text x="466" y="12" fill="#E1F2FA" font-size="10.5">Ruas Diblokir</text>
        </g>
      </svg>
    </div>
    """.strip()


def _load_osm_major_segments() -> List[Tuple[float, float, float, float]]:
    """Sample cached Banda Aceh OSM road segments once per process for crisp lightweight background."""
    global _OSM_EDGE_CACHE
    if _OSM_EDGE_CACHE is not None:
        return _OSM_EDGE_CACHE
    segments: List[Tuple[float, float, float, float]] = []
    if GRAPH_CACHE.exists():
        try:
            import osmnx as ox

            g = ox.load_graphml(GRAPH_CACHE)
            for idx, (u, v, _) in enumerate(g.edges(keys=True)):
                ed = _best_edge(g, u, v)
                highway = ed.get("highway", "")
                if isinstance(highway, list):
                    highway = highway[0] if highway else ""
                is_major = any(k in str(highway) for k in ("primary", "secondary", "trunk", "tertiary"))
                if not is_major and idx % 5 != 0:
                    continue
                segments.append(
                    (
                        float(g.nodes[u]["x"]),
                        float(g.nodes[u]["y"]),
                        float(g.nodes[v]["x"]),
                        float(g.nodes[v]["y"]),
                    )
                )
        except Exception:
            segments = []
    _OSM_EDGE_CACHE = segments
    return _OSM_EDGE_CACHE


def render_osm_map_svg(
    osm_polyline: Optional[Sequence[Tuple[float, float]]] = None,
    origin_coord: Optional[Tuple[float, float]] = None,
    target_shelter_id: Optional[str] = None,
    blocked_coord: Optional[Tuple[float, float, float]] = None,
) -> str:
    """Render real GPS OpenStreetMap road corridor for Banda Aceh in matching Glassmorphism SVG."""
    width, height = 780, 440
    pad_x, pad_y = 52, 40

    all_lons = [loc.lon for loc in (*DANGER_POINTS, *SHELTERS)]
    all_lats = [loc.lat for loc in (*DANGER_POINTS, *SHELTERS)]
    if origin_coord:
        all_lats.append(origin_coord[0])
        all_lons.append(origin_coord[1])
    if osm_polyline:
        for lat, lon in osm_polyline:
            all_lats.append(lat)
            all_lons.append(lon)

    min_lon = min(all_lons) - 0.006
    max_lon = max(all_lons) + 0.006
    min_lat = min(all_lats) - 0.006
    max_lat = max(all_lats) + 0.006

    def _px(lat: float, lon: float) -> Tuple[float, float]:
        nx = (lon - min_lon) / max(1e-6, max_lon - min_lon)
        ny = (lat - min_lat) / max(1e-6, max_lat - min_lat)
        sx = pad_x + nx * (width - 2 * pad_x)
        sy = height - pad_y - ny * (height - 2 * pad_y)
        return round(sx, 1), round(sy, 1)

    bg_segments = _load_osm_major_segments()
    road_lines = []
    for lon1, lat1, lon2, lat2 in bg_segments:
        if not (min_lon <= lon1 <= max_lon and min_lat <= lat1 <= max_lat):
            continue
        x1, y1 = _px(lat1, lon1)
        x2, y2 = _px(lat2, lon2)
        road_lines.append(
            f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#94a3b8" stroke-width="0.9" opacity="0.42"/>'
        )

    blocked_svg = ""
    if blocked_coord and blocked_coord[2] > 0:
        bx, by = _px(blocked_coord[0], blocked_coord[1])
        deg_lat = blocked_coord[2] / 111320.0
        r_px = max(10.0, min(60.0, (deg_lat / max(1e-6, max_lat - min_lat)) * (height - 2 * pad_y)))
        blocked_svg = (
            f'<circle cx="{bx}" cy="{by}" r="{r_px:.1f}" fill="rgba(248,113,113,0.18)" '
            f'stroke="#F87171" stroke-width="2" stroke-dasharray="5 3">'
            f"<title>Zona Blokade ({blocked_coord[2]:.0f} m)</title></circle>"
        )

    route_svg = ""
    if osm_polyline and len(osm_polyline) >= 2:
        pts = " ".join(f"{_px(lat, lon)[0]},{_px(lat, lon)[1]}" for lat, lon in osm_polyline)
        route_svg = (
            f'<polyline points="{pts}" fill="none" stroke="#0369a1" stroke-width="4.2" stroke-linecap="round" stroke-linejoin="round"/>'
            f'<polyline points="{pts}" fill="none" stroke="#ffffff" stroke-width="1.6" stroke-dasharray="6 5"/>'
        )

    markers_svg: List[str] = []
    for loc in DANGER_POINTS:
        sx, sy = _px(loc.lat, loc.lon)
        tip = html.escape(f"{loc.name} | Estimasi pengungsi: {loc.quantity} jiwa")
        markers_svg.append(
            f'<g><circle cx="{sx}" cy="{sy}" r="5.5" fill="#F87171" stroke="#E1F2FA" stroke-width="1.5">'
            f"<title>{tip}</title></circle>"
            f'<text x="{sx}" y="{sy - 9}" text-anchor="middle" fill="#991B1B" font-size="9.5">{html.escape(_friendly_label(loc.id))}</text></g>'
        )

    for sh in SHELTERS:
        sx, sy = _px(sh.lat, sh.lon)
        is_target = target_shelter_id == sh.id
        tip = html.escape(f"{sh.name} | Kapasitas: {sh.quantity} jiwa")
        markers_svg.append(
            f'<g><rect x="{sx - 6}" y="{sy - 6}" width="12" height="12" rx="3" fill="#34D399" '
            f'stroke="{"#E1F2FA" if is_target else "#065F46"}" stroke-width="{2.4 if is_target else 1.4}">'
            f"<title>{tip}</title></rect>"
            f'<text x="{sx}" y="{sy + 16}" text-anchor="middle" fill="{"#0f172a" if is_target else "#065F46"}" '
            f'font-size="9.5" font-weight="{"700" if is_target else "500"}">{html.escape(_friendly_label(sh.id))}</text></g>'
        )

    if origin_coord:
        ox_px, oy_px = _px(origin_coord[0], origin_coord[1])
        markers_svg.append(
            f'<circle cx="{ox_px}" cy="{oy_px}" r="7.5" fill="#4FB3DA" stroke="#FFFFFF" stroke-width="2.2">'
            f"<title>Titik Asal GPS ({origin_coord[0]:.5f}, {origin_coord[1]:.5f})</title></circle>"
        )

    return f"""
    <div class="svg-map-shell">
      <svg viewBox="0 0 {width} {height}" width="100%" height="auto" role="img" aria-label="Peta Rute Jalan Raya Banda Aceh">
        <rect x="0" y="0" width="{width}" height="{height}" rx="12" fill="#f8fafc" stroke="#cbd5e1"/>
        {''.join(road_lines)}
        {blocked_svg}
        {route_svg}
        {''.join(markers_svg)}
      </svg>
    </div>
    """.strip()


def build_ga_convergence_figure(history: Sequence[Dict[str, Any]]) -> Any:
    """Render the GA convergence curve on the dashboard's dark panel palette."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(6.2, 2.8), dpi=130)
    fig.patch.set_facecolor("#111822")
    ax.set_facecolor("#111822")
    gens = [h["generation"] + 1 for h in history]
    fits = [h["best_fitness"] for h in history]
    ax.plot(gens, fits, color="#58d9ff", linewidth=2.4)
    ax.set_title("Konvergensi GA", color="#f3f7fc", fontsize=10.5, pad=8, loc="left", fontweight="semibold")
    ax.set_xlabel("Generasi", color="#9faec1", fontsize=8.5)
    ax.set_ylabel("Fitness terbaik", color="#9faec1", fontsize=8.5)
    ax.tick_params(colors="#9faec1", labelsize=8)
    ax.grid(axis="y", color="#c4deff", alpha=0.13, linestyle="-")
    for name, spine in ax.spines.items():
        spine.set_visible(name == "bottom")
        spine.set_color("#c4deff38")
    fig.tight_layout()
    return fig
