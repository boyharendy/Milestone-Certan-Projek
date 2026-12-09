"""Interactive Folium/Leaflet map builder for Banda Aceh real evacuation routing & GA fleets."""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Sequence, Tuple

import folium

from src.data_loader import Location

_BANDA_ACEH_CENTER = (5.5525, 95.3050)
_TRUCK_COLORS = ("#1f77b4", "#2ca02c", "#9467bd", "#ff7f0e", "#e377c2", "#17becf", "#8c564b", "#bcbd22")


def _shelter_color(occupancy: int, capacity: int, status: str) -> str:
    if status != "OPEN" or occupancy >= capacity:
        return "red"
    ratio = occupancy / max(1, capacity)
    if ratio >= 0.75:
        return "orange"
    return "green"


def build_evacuation_map(
    shelters: Sequence[Dict[str, Any]],
    dangers: Sequence[Location],
    active_route: Optional[Dict[str, Any]] = None,
    ga_routes: Optional[Sequence[Dict[str, Any]]] = None,
    blocked_zones: Optional[Sequence[Tuple[float, float, float]]] = None,
    clicked_origin: Optional[Tuple[float, float]] = None,
) -> folium.Map:
    """Build interactive OpenStreetMap Banda Aceh map with real shelters, zones, and OSM routes."""
    fmap = folium.Map(location=_BANDA_ACEH_CENTER, zoom_start=13, tiles="OpenStreetMap", control_scale=True)

    danger_group = folium.FeatureGroup(name="5 Titik Bahaya Pesisir", show=True)
    for d in dangers:
        popup_html = (
            f"<b>{d.name}</b><br>"
            f"ID: <code>{d.id}</code><br>"
            f"Estimasi Pengungsi: <b>{d.quantity} jiwa</b><br>"
            f"GPS: {d.lat:.5f}, {d.lon:.5f}"
        )
        folium.Marker(
            location=[d.lat, d.lon],
            tooltip=f"Zona Bahaya: {d.name}",
            popup=folium.Popup(popup_html, max_width=280),
            icon=folium.Icon(color="red", icon="exclamation-triangle", prefix="fa"),
        ).add_to(danger_group)
    danger_group.add_to(fmap)

    shelter_group = folium.FeatureGroup(name="6 Shelter Tsunami BPBD", show=True)
    for sh in shelters:
        lat = float(sh.get("lat", 0.0))
        lon = float(sh.get("lon", 0.0))
        if not lat or not lon:
            continue
        cap = int(sh.get("capacity", 0))
        occ = int(sh.get("current_occupancy", 0))
        rem = int(sh.get("remaining_capacity", cap - occ))
        status = str(sh.get("status", "OPEN"))
        color = _shelter_color(occ, cap, status)
        pct = round((occ / max(1, cap)) * 100.0, 1)
        popup_html = (
            f"<b>{sh['name']}</b><br>"
            f"ID: <code>{sh['shelter_id']}</code> | Status: <b>{status}</b><br>"
            f"Okupansi: <b>{occ:,} / {cap:,} jiwa ({pct}%)</b><br>"
            f"Sisa Daya Tampung: <b>{rem:,} jiwa</b><br>"
            f"GPS: {lat:.5f}, {lon:.5f}"
        )
        folium.Marker(
            location=[lat, lon],
            tooltip=f"Shelter: {sh['shelter_id']} (Sisa {rem:,})",
            popup=folium.Popup(popup_html, max_width=300),
            icon=folium.Icon(color=color, icon="building", prefix="fa"),
        ).add_to(shelter_group)
    shelter_group.add_to(fmap)

    if clicked_origin is not None:
        folium.Marker(
            location=[float(clicked_origin[0]), float(clicked_origin[1])],
            tooltip="Titik Asal Terpilih",
            popup=f"Titik Asal GPS: {clicked_origin[0]:.5f}, {clicked_origin[1]:.5f}",
            icon=folium.Icon(color="blue", icon="crosshairs", prefix="fa"),
        ).add_to(fmap)

    if blocked_zones:
        block_group = folium.FeatureGroup(name="Zona Jalan Terblokir", show=True)
        for z_lat, z_lon, radius_m in blocked_zones:
            folium.Circle(
                location=[float(z_lat), float(z_lon)],
                radius=float(radius_m),
                color="#b91c1c",
                fill=True,
                fill_color="#ef4444",
                fill_opacity=0.28,
                tooltip=f"Blokade Jalan (Radius {int(radius_m)} m)",
            ).add_to(block_group)
        block_group.add_to(fmap)

    if active_route and active_route.get("ok") and active_route.get("polyline"):
        polyline: List[Tuple[float, float]] = active_route["polyline"]
        route_label = (
            f"Rute OSM -> {active_route.get('target_shelter')} "
            f"({active_route.get('distance_km')} km | {active_route.get('drive_time_min')} mnt)"
        )
        folium.PolyLine(
            locations=polyline,
            color="#0284c7",
            weight=6,
            opacity=0.9,
            tooltip=route_label,
        ).add_to(fmap)

    if ga_routes:
        ga_group = folium.FeatureGroup(name="Rute Alokasi Armada GA", show=True)
        for idx, truck in enumerate(ga_routes):
            color = _TRUCK_COLORS[idx % len(_TRUCK_COLORS)]
            for leg in truck.get("legs", []):
                pts = leg.get("polyline") or []
                if len(pts) >= 2:
                    folium.PolyLine(
                        locations=pts,
                        color=color,
                        weight=5,
                        opacity=0.85,
                        tooltip=(
                            f"{truck['truck_id']}: {leg['danger_zone']} -> {leg['shelter_id']} "
                            f"({leg.get('drive_time_min')} mnt, {truck.get('total_demand')} jiwa)"
                        ),
                    ).add_to(ga_group)
        ga_group.add_to(fmap)

    folium.LayerControl(collapsed=False).add_to(fmap)
    return fmap
