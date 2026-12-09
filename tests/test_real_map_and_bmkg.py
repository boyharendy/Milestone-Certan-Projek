"""TDD tests for real Banda Aceh OSM router, live BMKG earthquake feed, and Folium map builder."""

from __future__ import annotations

import json
import urllib.error
from pathlib import Path
from typing import Dict

import folium
import networkx as nx
import pytest

from src.data_loader import Location


def _grid_graph() -> nx.MultiDiGraph:
    """Synthetic connected road grid near Banda Aceh (each edge = 500 m, 60 s)."""
    g = nx.MultiDiGraph(crs="EPSG:4326")
    lat0, lon0, step = 5.540, 95.280, 0.01
    for r in range(5):
        for c in range(5):
            g.add_node(r * 5 + c, y=lat0 + r * step, x=lon0 + c * step)
    for r in range(5):
        for c in range(5):
            for dr, dc in ((0, 1), (1, 0)):
                rr, cc = r + dr, c + dc
                if rr < 5 and cc < 5:
                    u, v = r * 5 + c, rr * 5 + cc
                    for a, b in ((u, v), (v, u)):
                        g.add_edge(a, b, length=500.0, travel_time=60.0, name=f"Jalan_{r}_{c}_{rr}_{cc}")
    return g


def test_bmkg_parse_and_aceh_distance(monkeypatch):
    from src.bmkg_service import fetch_latest_bmkg_earthquake, parse_bmkg_payload

    tsunami_sample = {
        "Infogempa": {
            "gempa": {
                "Tanggal": "09 Des 2026",
                "Jam": "14:00:00 WIB",
                "Coordinates": "5.10,94.90",
                "Magnitude": "7.2",
                "Kedalaman": "15 km",
                "Wilayah": "110 km BaratDaya BANDA ACEH",
                "Potensi": "Berpotensi TSUNAMI untuk diteruskan pada masyarakat",
                "Dirasakan": "IV Banda Aceh",
            }
        }
    }
    parsed = parse_bmkg_payload(tsunami_sample)
    assert parsed["ok"] is True
    assert parsed["magnitude"] == 7.2
    assert parsed["aceh_alert_level"] == "SIAGA_TSUNAMI"
    assert parsed["distance_to_banda_aceh_km"] < 150.0

    moderate_near = {
        "Infogempa": {
            "gempa": {
                "Tanggal": "09 Des 2026",
                "Jam": "14:05:00 WIB",
                "Coordinates": "4.80,95.40",
                "Magnitude": "5.3",
                "Kedalaman": "25 km",
                "Wilayah": "Aceh Jaya",
                "Potensi": "Tidak berpotensi tsunami",
            }
        }
    }
    assert parse_bmkg_payload(moderate_near)["aceh_alert_level"] == "WASPADA"

    far_small = {
        "Infogempa": {
            "gempa": {
                "Tanggal": "09 Des 2026",
                "Jam": "14:10:00 WIB",
                "Coordinates": "-8.55,116.04",
                "Magnitude": "2.6",
                "Kedalaman": "10 km",
                "Wilayah": "Lombok Barat",
                "Potensi": "Gempa ini dirasakan",
            }
        }
    }
    assert parse_bmkg_payload(far_small)["aceh_alert_level"] == "AMAN"

    def _raise_offline(*args, **kwargs):
        raise urllib.error.URLError("offline")

    monkeypatch.setattr("src.bmkg_service.urllib.request.urlopen", _raise_offline)
    fallback = fetch_latest_bmkg_earthquake(timeout=1.0)
    assert fallback["ok"] is False
    assert fallback["source"] == "bmkg_offline_fallback"
    assert "aceh_alert_level" in fallback


def test_osm_router_computes_real_curved_route_and_reroutes():
    from src.osm_router import route_from_coordinates

    g = _grid_graph()
    orig_edge_count = g.number_of_edges()
    shelters = (
        Location("S_North", "Shelter Utara", 5.560, 95.300, "shelter", 1000),
        Location("S_South", "Shelter Selatan", 5.540, 95.320, "shelter", 2000),
    )

    normal = route_from_coordinates(
        origin_lat=5.540,
        origin_lon=95.280,
        graph=g,
        shelters=shelters,
        congestion_factor=1.25,
    )
    assert normal["ok"] is True
    assert normal["target_shelter"] == "S_North"
    assert len(normal["polyline"]) >= 3
    assert normal["distance_km"] == pytest.approx(2.0, abs=1e-6)
    assert normal["drive_time_min"] == pytest.approx(5.0, abs=1e-6)
    assert normal["walk_time_min"] > normal["drive_time_min"]
    assert len(normal["alternatives"]) == 2
    assert len(normal["street_names"]) >= 1

    # Block corridor right near S_North -> must reroute to S_South without mutating base graph g
    rerouted = route_from_coordinates(
        origin_lat=5.540,
        origin_lon=95.280,
        blocked_zones=[(5.560, 95.300, 1200.0)],
        graph=g,
        shelters=shelters,
    )
    assert rerouted["ok"] is True
    assert rerouted["target_shelter"] == "S_South"
    assert g.number_of_edges() == orig_edge_count


def test_osm_router_real_banda_aceh_cached_graph():
    from src.osm_router import route_from_coordinates

    res = route_from_coordinates(origin_lat=5.56080, origin_lon=95.28650)
    assert res["ok"] is True
    assert len(res["polyline"]) >= 3
    assert res["distance_km"] > 0.1
    assert res["target_shelter"] in {
        "Escape_Building_Lambung",
        "Escape_Building_Alue_Deah",
        "Escape_Building_Deah_Glumpang",
        "TDMRC_Ulee_Lheue",
        "Museum_Tsunami",
        "Dataran_Tinggi_Mata_Ie",
    }


def test_map_builder_renders_valid_folium_html():
    from src.data_loader import DANGER_POINTS, SHELTERS
    from src.map_builder import build_evacuation_map

    shelters_rows = [
        {
            "shelter_id": s.id,
            "name": s.name,
            "capacity": s.quantity,
            "current_occupancy": 200,
            "remaining_capacity": s.quantity - 200,
            "status": "OPEN",
            "lat": s.lat,
            "lon": s.lon,
        }
        for s in SHELTERS
    ]
    active_route = {
        "ok": True,
        "target_shelter": "TDMRC_Ulee_Lheue",
        "target_shelter_name": "Gedung TDMRC / Escape Building Ulee Lheue (USK-BRR)",
        "distance_km": 0.81,
        "drive_time_min": 0.62,
        "walk_time_min": 10.8,
        "polyline": [(5.56080, 95.28650), (5.55700, 95.28610), (5.55388, 95.28573)],
    }
    fmap = build_evacuation_map(
        shelters=shelters_rows,
        dangers=list(DANGER_POINTS),
        active_route=active_route,
        blocked_zones=[(5.558, 95.289, 250.0)],
        clicked_origin=(5.56080, 95.28650),
    )
    assert isinstance(fmap, folium.Map)
    html = fmap.get_root().render()
    assert "Escape Building Ulee Lheue" in html or "TDMRC_Ulee_Lheue" in html
    assert "Museum Tsunami Aceh" in html
