"""TDD tests for real-life Leaflet map, 25k-node OSM A* vs UCS, Banda Aceh geocoder, and live SQLite coupling."""

from __future__ import annotations

import json
from pathlib import Path

import pytest


def test_db_manages_blocked_zones_hazard_demands_and_live_updates(tmp_path: Path):
    from src.bpbd_db import BPBDDatabase

    db = BPBDDatabase(tmp_path / "real_ops.db")
    db.initialize(reset=True)

    demands = db.list_hazard_demands()
    assert len(demands) == 5
    assert sum(d["evacuee_estimate"] for d in demands) == 2000

    updated = db.update_hazard_demand("Peunayong", 650)
    assert updated["evacuee_estimate"] == 650

    zone = db.add_blocked_zone(
        label="Simpang Jam Banjir",
        lat=5.5540,
        lon=95.3170,
        radius_m=300.0,
        reason="Genangan pasca gempa",
    )
    assert zone["zone_id"] >= 1
    assert len(db.list_blocked_zones(active_only=True)) == 1

    db.remove_blocked_zone(zone["zone_id"])
    assert db.list_blocked_zones(active_only=True) == []

    # Release DEPLOYED truck TRK-07 back to READY and adjust shelter status
    fleet_res = db.update_fleet_status("TRK-07", "READY")
    assert fleet_res["status"] == "READY"
    sh_res = db.update_shelter_status("Escape_Building_Lambung", status="FULL")
    assert sh_res["status"] == "FULL"


def test_real_osm_ucs_vs_astar_matches_optimal_cost_and_avoids_blockades():
    from src.osm_search import compare_osm_ucs_astar

    baseline = compare_osm_ucs_astar(origin_lat=5.56080, origin_lon=95.28650)
    assert baseline["ok"] is True
    assert baseline["astar_cost"] == pytest.approx(baseline["ucs_cost"], rel=1e-5)
    assert baseline["astar_expanded"] <= baseline["ucs_expanded"]
    assert baseline["distance_km"] > 0.2
    assert len(baseline["polyline"]) >= 3

    # Block street segment in front of TDMRC Ulee Lheue (150m radius) -> must detour to Lambung
    rerouted = compare_osm_ucs_astar(
        origin_lat=5.56080,
        origin_lon=95.28650,
        blocked_zones=[(5.5542, 95.2860, 150.0)],
    )
    assert rerouted["ok"] is True
    assert rerouted["astar_cost"] == pytest.approx(rerouted["ucs_cost"], rel=1e-5)
    assert rerouted["target_shelter"] != "TDMRC_Ulee_Lheue" or rerouted["astar_cost"] > baseline["astar_cost"]

    # Giant peninsula-wide cut (450m radius) gracefully reports no open path instead of crashing
    cut_off = compare_osm_ucs_astar(
        origin_lat=5.56080,
        origin_lon=95.28650,
        blocked_zones=[(5.5542, 95.2860, 450.0)],
    )
    assert cut_off["ok"] is False


def test_geocoder_resolves_coordinates_presets_and_banda_aceh_streets():
    from src.geocoding import resolve_banda_aceh_location

    coord = resolve_banda_aceh_location("5.5535, 95.3175", allow_network=False)
    assert coord["ok"] is True
    assert coord["lat"] == pytest.approx(5.5535, abs=1e-4)
    assert coord["lon"] == pytest.approx(95.3175, abs=1e-4)
    assert coord["source"] == "gps_coordinates"

    shelter = resolve_banda_aceh_location("Museum Tsunami", allow_network=False)
    assert shelter["ok"] is True
    assert 5.50 < shelter["lat"] < 5.60

    street = resolve_banda_aceh_location("Iskandar Muda", allow_network=False)
    assert street["ok"] is True
    assert 5.50 < street["lat"] < 5.60
    assert street["source"] == "osm_local_street"

    outside = resolve_banda_aceh_location("-6.2000, 106.8166", allow_network=False)
    assert outside["ok"] is False


def test_real_leaflet_map_renders_safe_iframe_with_layers_and_routes():
    from src.ui.real_map import render_real_leaflet_map

    html_out = render_real_leaflet_map(
        shelters=[
            {
                "shelter_id": "Museum_Tsunami",
                "name": "Museum Tsunami <script>x</script>",
                "capacity": 3500,
                "current_occupancy": 600,
                "remaining_capacity": 2900,
                "status": "OPEN",
                "lat": 5.54772,
                "lon": 95.31508,
            }
        ],
        hazard_demands=[
            {
                "danger_point": "Ulee_Lheue",
                "name": "Pelabuhan Ulee Lheue",
                "lat": 5.56080,
                "lon": 95.28650,
                "evacuee_estimate": 450,
            }
        ],
        blocked_zones=[
            {"label": "Jembatan Putus", "lat": 5.5570, "lon": 95.2910, "radius_m": 250.0, "reason": "Retak"}
        ],
        routes=[
            {"label": "Rute Evakuasi Utama", "color": "#4FB3DA", "polyline": [[5.5608, 95.2865], [5.5547, 95.2927]]}
        ],
    )
    assert "<iframe" in html_out
    assert "srcdoc=" in html_out
    assert "leaflet" in html_out.lower()
    assert "basemaps.cartocdn.com" not in html_out
    assert "World_Dark_Gray_Base" in html_out
    assert "World_Street_Map" in html_out
    assert "tile.openstreetmap.org" in html_out
    assert "World_Imagery" in html_out
    assert "&lt;script&gt;x&lt;/script&gt;" in html_out or "\\u003cscript\\u003e" in html_out


def test_ops_service_real_coupling_syncs_blockades_and_ga_routes(tmp_path: Path):
    from src.ui.backend_bridge import DashboardService

    service = DashboardService(db_path=tmp_path / "coupled.db", api_key="", retriever=object())
    blk = service.add_blocked_zone_record("Jalan Depan TDMRC Ulee Lheue", 5.5542, 95.2860, 150.0, "Gempa")
    assert blk["ok"] is True

    # Real OSM UCS vs A* honors SQLite blocked_zones automatically
    osm_astar = service.run_real_osm_comparison(
        location_query="Ulee_Lheue",
        origin_lat=5.56080,
        origin_lon=95.28650,
        congestion_factor=1.2,
    )
    assert osm_astar["ok"] is True
    assert osm_astar["astar_cost"] == pytest.approx(osm_astar["ucs_cost"], rel=1e-5)
    assert "<iframe" in osm_astar["map_html"]

    # Live GA reads SQLite remaining shelter capacities, demands, & active blockades + plots truck polylines
    ga_res = service.run_ga_optimization(num_trucks=5, truck_capacity=600, pop_size=12, generations=10, sync_live_db=True)
    assert ga_res["ok"] is True
    assert "<iframe" in ga_res["map_html"]
    assert ga_res["summary"]["is_feasible"] is True

    # MCP server osm handler automatically honors default DB blocked_zones when called
    from src.mcp_server import handle_hitung_rute_osm_riil

    res_json = json.loads(
        handle_hitung_rute_osm_riil(
            origin_lat=5.56080,
            origin_lon=95.28650,
            db_path=tmp_path / "coupled.db",
        )
    )
    assert res_json["ok"] is True
    assert res_json["data"]["active_db_blockades"] == 1
