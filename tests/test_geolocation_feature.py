"""TDD tests for browser geolocation ('Lokasi Saat Ini') on Peta & Rute."""

from __future__ import annotations

import json
from pathlib import Path

import pytest


def test_parse_geolocation_payload_handles_inside_outside_and_errors():
    from src.ui.geolocation import parse_geolocation_payload

    inside = parse_geolocation_payload(
        json.dumps({"ok": True, "lat": 5.5542, "lon": 95.2911, "accuracy": 18.4})
    )
    assert inside["ok"] is True
    assert inside["inside_banda_aceh"] is True
    assert inside["lat"] == pytest.approx(5.5542, abs=1e-5)
    assert inside["lon"] == pytest.approx(95.2911, abs=1e-5)
    assert inside["accuracy_m"] == pytest.approx(18.4, abs=0.1)

    # Outside Banda Aceh (IT Del Laguboti) must be honestly flagged with distance
    outside = parse_geolocation_payload(
        json.dumps({"ok": True, "lat": 2.3857, "lon": 99.1486, "accuracy": 30.0})
    )
    assert outside["ok"] is True
    assert outside["inside_banda_aceh"] is False
    assert outside["distance_to_banda_aceh_km"] > 350.0

    # Permission denied / timeout / malformed payloads must return safe structured error
    denied = parse_geolocation_payload(
        json.dumps({"ok": False, "code": 1, "error": "User denied Geolocation"})
    )
    assert denied["ok"] is False
    assert "ditolak" in denied["message"].lower() or "izin" in denied["message"].lower()

    timeout_err = parse_geolocation_payload(json.dumps({"ok": False, "code": 3, "error": "Timeout"}))
    assert timeout_err["ok"] is False
    assert "waktu" in timeout_err["message"].lower()

    bad = parse_geolocation_payload("not-json")
    assert bad["ok"] is False
    assert bad["message"]


def test_handle_current_location_routes_inside_and_guards_outside(tmp_path: Path):
    from src.ui.backend_bridge import DashboardService
    from src.ui.geolocation import handle_current_location_astar, handle_current_location_osm

    svc = DashboardService(db_path=tmp_path / "geo.db", api_key="", retriever=object())

    # 1. Tab 1 UCS vs A* from live GPS inside Banda Aceh
    payload_in = json.dumps({"ok": True, "lat": 5.56080, "lon": 95.28650, "accuracy": 14.0})
    q_txt, map_html, summary_md, rows = handle_current_location_astar(svc, payload_in, "fallback", 1.2)
    assert q_txt == "5.56080, 95.28650"
    assert "<iframe" in map_html
    assert len(rows) == 2
    assert "5.56080" in summary_md

    # 2. Tab 2 OSM emergency routing from live GPS inside Banda Aceh
    free_q, preset_dd, lat_out, lon_out, osm_map, osm_md, alts = handle_current_location_osm(
        svc, payload_in, "Otomatis Terdekat", 1.2, False, 5.5570, 95.2910, 250.0
    )
    assert free_q == ""
    assert preset_dd == "Koordinat Kustom"
    assert lat_out == pytest.approx(5.56080, abs=1e-5)
    assert lon_out == pytest.approx(95.28650, abs=1e-5)
    assert "<iframe" in osm_map
    assert len(alts) >= 1
    assert "Lokasi Saat Ini" in osm_md or "Banda Aceh" in osm_md

    # 3. GPS outside Banda Aceh (Laguboti) must NOT fake a Banda Aceh route
    payload_out = json.dumps({"ok": True, "lat": 2.38570, "lon": 99.14860, "accuracy": 25.0})
    q_out, map_out, md_out, rows_out = handle_current_location_astar(svc, payload_out, "Peunayong", 1.2)
    assert q_out == "Peunayong"
    assert rows_out == []
    assert "di luar" in md_out.lower()
    assert "2.38570" in md_out

    free_o, preset_o, lat_o, lon_o, map_o2, md_o2, alts_o2 = handle_current_location_osm(
        svc, payload_out, "Otomatis Terdekat", 1.2, False, 5.5570, 95.2910, 250.0
    )
    assert preset_o == "Koordinat Kustom"
    assert lat_o == pytest.approx(2.38570, abs=1e-5)
    assert lon_o == pytest.approx(99.14860, abs=1e-5)
    assert alts_o2 == []
    assert "di luar" in md_o2.lower()

    # Manual submit on Koordinat Kustom outside Banda Aceh is also guarded cleanly
    manual_oob = svc.run_osm_gps_route(
        origin_preset="Koordinat Kustom",
        origin_lat=2.38570,
        origin_lon=99.14860,
        target_shelter_id="Otomatis Terdekat",
        congestion_factor=1.2,
        block_zone=False,
        blocked_lat=None,
        blocked_lon=None,
        blocked_radius_m=250.0,
    )
    assert manual_oob["ok"] is False
    assert "di luar" in manual_oob["summary_md"].lower()


def test_navigation_view_wires_geolocation_buttons_and_clean_labels(tmp_path: Path):
    from app import build_app
    from src.ui.backend_bridge import DashboardService

    svc = DashboardService(db_path=tmp_path / "ui_geo.db", api_key="", retriever=object())
    demo, _ = build_app(service=svc)

    by_id = {getattr(c, "elem_id", None): c for c in demo.blocks.values() if getattr(c, "elem_id", None)}
    assert "btn-geo-astar" in by_id
    assert "btn-geo-osm" in by_id
    assert "geo-payload-astar" in by_id
    assert "geo-payload-osm" in by_id
    assert "Lokasi Saat Ini" in str(getattr(by_id["btn-geo-astar"], "value", ""))
    assert "Lokasi Saat Ini" in str(getattr(by_id["btn-geo-osm"], "value", ""))
