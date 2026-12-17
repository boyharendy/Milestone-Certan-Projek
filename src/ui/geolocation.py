"""Browser GPS geolocation helpers and Banda Aceh coverage guard for Peta & Rute."""

from __future__ import annotations

import json
import math
from typing import Any, Dict, Optional, Tuple

from src.data_loader import haversine_m
from src.geocoding import _within_banda_aceh
from src.ui.real_map import render_real_leaflet_map

BANDA_ACEH_CENTER: Tuple[float, float] = (5.5565, 95.3055)


def build_geolocation_js(keep_count: int) -> str:
    """Return Gradio async JS snippet reading browser GPS while preserving trailing keep_count args."""
    return f"""
    async (...args) => {{
      const rest = args.slice(1, {1 + int(keep_count)});
      const done = (payload) => [JSON.stringify(payload), ...rest];
      if (typeof navigator === "undefined" || !navigator.geolocation) {{
        return done({{ok: false, code: "UNSUPPORTED", error: "Browser tidak mendukung layanan geolokasi."}});
      }}
      try {{
        const pos = await new Promise((resolve, reject) =>
          navigator.geolocation.getCurrentPosition(resolve, reject, {{
            enableHighAccuracy: true,
            timeout: 10000,
            maximumAge: 0,
          }})
        );
        return done({{
          ok: true,
          lat: pos.coords.latitude,
          lon: pos.coords.longitude,
          accuracy: pos.coords.accuracy,
        }});
      }} catch (err) {{
        return done({{
          ok: false,
          code: err && err.code !== undefined ? err.code : "ERROR",
          error: err && err.message ? err.message : "Gagal membaca lokasi GPS perangkat.",
        }});
      }}
    }}
    """.strip()


def format_geolocation_error(code: Any, detail: str = "") -> str:
    """Translate browser GeolocationPositionError codes into actionable Indonesian guidance."""
    code_str = str(code or "").strip().upper()
    if code_str == "1":
        return (
            "**Izin Lokasi Ditolak:** Aktifkan izin *Location* pada browser untuk situs ini, "
            "lalu klik **Lokasi Saat Ini** kembali atau pilih lokasi pada peta."
        )
    if code_str == "2":
        return (
            "**Sinyal Lokasi Tidak Tersedia:** Perangkat gagal mendeteksi posisi GPS. "
            "Pastikan layanan lokasi sistem aktif atau klik langsung peta Banda Aceh."
        )
    if code_str == "3":
        return "**Permintaan Lokasi Habis Waktu (Timeout):** Sinyal GPS lambat merespons dalam 10 detik. Silakan coba lagi."
    if code_str == "UNSUPPORTED":
        return "**Browser Tidak Mendukung GPS:** Peramban Anda tidak menyediakan API geolokasi."
    suffix = f" ({detail})" if detail else ""
    return f"**Gagal Membaca Lokasi Saat Ini:** Tidak dapat mengambil koordinat perangkat{suffix}."


def validate_banda_aceh_coords(lat: float, lon: float) -> Optional[str]:
    """Return Indonesian coverage notice if (lat, lon) falls outside Banda Aceh evacuation graph."""
    if _within_banda_aceh(float(lat), float(lon)):
        return None
    dist_km = haversine_m(float(lat), float(lon), BANDA_ACEH_CENTER[0], BANDA_ACEH_CENTER[1]) / 1000.0
    return (
        f"**Lokasi Saat Ini Di Luar Wilayah Banda Aceh (`{lat:.5f}, {lon:.5f}`)**\n\n"
        f"- Jarak posisi Anda ke pusat Kota Banda Aceh sekitar **`{dist_km:,.1f} km`**.\n"
        "- Jaringan jalan evakuasi tsunami pada sistem ini mencakup wilayah Banda Aceh & Aceh Besar "
        "(`Lat 5.40–5.70`, `Lon 95.15–95.50`).\n"
        "- Pilih salah satu titik pesisir atau klik langsung pada peta Banda Aceh untuk menguji simulasi rute."
    ).replace(",", ".", 1) if dist_km >= 1000 else (
        f"**Lokasi Saat Ini Di Luar Wilayah Banda Aceh (`{lat:.5f}, {lon:.5f}`)**\n\n"
        f"- Jarak posisi Anda ke pusat Kota Banda Aceh sekitar **`{dist_km:.1f} km`**.\n"
        "- Jaringan jalan evakuasi tsunami pada sistem ini mencakup wilayah Banda Aceh & Aceh Besar "
        "(`Lat 5.40–5.70`, `Lon 95.15–95.50`).\n"
        "- Pilih salah satu titik pesisir atau klik langsung pada peta Banda Aceh untuk menguji simulasi rute."
    )


def parse_geolocation_payload(raw_payload: Optional[str]) -> Dict[str, Any]:
    """Parse browser GPS JSON payload safely without raising exceptions on malformed input."""
    text = (raw_payload or "").strip()
    if not text:
        return {"ok": False, "message": format_geolocation_error("ERROR", "payload kosong")}
    try:
        data = json.loads(text)
    except Exception:
        return {"ok": False, "message": format_geolocation_error("ERROR", "format data GPS tidak valid")}
    if not isinstance(data, dict):
        return {"ok": False, "message": format_geolocation_error("ERROR", "format data GPS tidak valid")}
    if not data.get("ok"):
        return {"ok": False, "message": format_geolocation_error(data.get("code"), str(data.get("error") or ""))}
    try:
        lat = float(data["lat"])
        lon = float(data["lon"])
    except (KeyError, TypeError, ValueError):
        return {"ok": False, "message": format_geolocation_error("ERROR", "koordinat tidak lengkap")}
    if not (math.isfinite(lat) and math.isfinite(lon) and -90.0 <= lat <= 90.0 and -180.0 <= lon <= 180.0):
        return {"ok": False, "message": format_geolocation_error("ERROR", "koordinat di luar rentang bumi")}

    raw_acc = data.get("accuracy")
    acc_m = float(raw_acc) if raw_acc is not None and math.isfinite(float(raw_acc)) else None
    inside = _within_banda_aceh(lat, lon)
    dist_km = haversine_m(lat, lon, BANDA_ACEH_CENTER[0], BANDA_ACEH_CENTER[1]) / 1000.0
    return {
        "ok": True,
        "lat": round(lat, 6),
        "lon": round(lon, 6),
        "accuracy_m": round(acc_m, 1) if acc_m is not None else None,
        "inside_banda_aceh": inside,
        "distance_to_banda_aceh_km": round(dist_km, 2),
        "message": validate_banda_aceh_coords(lat, lon) or f"Lokasi Saat Ini ({lat:.5f}, {lon:.5f})",
    }


def _idle_banda_aceh_map(svc: Any) -> str:
    return render_real_leaflet_map(
        shelters=svc.db.list_shelters(),
        hazard_demands=svc.db.list_hazard_demands(),
        blocked_zones=svc.db.list_blocked_zones(active_only=True),
    )


def handle_current_location_astar(
    svc: Any,
    raw_payload: str,
    current_query: str,
    congestion_factor: Any,
) -> Tuple[str, str, str, list]:
    """Compute UCS vs A* route from live browser geolocation when inside Banda Aceh."""
    parsed = parse_geolocation_payload(raw_payload)
    if not parsed["ok"]:
        return current_query or "", _idle_banda_aceh_map(svc), parsed["message"], []
    if not parsed["inside_banda_aceh"]:
        return current_query or "", _idle_banda_aceh_map(svc), parsed["message"], []

    lat, lon = parsed["lat"], parsed["lon"]
    coord_text = f"{lat:.5f}, {lon:.5f}"
    out = svc.run_real_osm_comparison(
        location_query="",
        origin_lat=lat,
        origin_lon=lon,
        congestion_factor=float(congestion_factor if congestion_factor is not None else 1.2),
    )
    acc_txt = f" (±{parsed['accuracy_m']:.0f} m)" if parsed.get("accuracy_m") is not None else ""
    banner = f"**Lokasi Saat Ini Terdeteksi:** `{coord_text}`{acc_txt}\n\n"
    return coord_text, out["map_html"], banner + out["summary_md"], out["comparison_rows"]


def handle_current_location_osm(
    svc: Any,
    raw_payload: str,
    target_shelter: str,
    congestion_factor: Any,
    blk_on: bool,
    blk_lat: Any,
    blk_lon: Any,
    blk_rad: Any,
) -> Tuple[Any, ...]:
    """Populate custom coordinates and compute nearest-shelter OSM route from browser GPS."""
    parsed = parse_geolocation_payload(raw_payload)
    if not parsed["ok"]:
        import gradio as gr

        return gr.skip(), gr.skip(), gr.skip(), gr.skip(), _idle_banda_aceh_map(svc), parsed["message"], []

    lat = round(float(parsed["lat"]), 5)
    lon = round(float(parsed["lon"]), 5)
    if not parsed["inside_banda_aceh"]:
        return "", "Koordinat Kustom", lat, lon, _idle_banda_aceh_map(svc), parsed["message"], []

    out = svc.run_osm_gps_route(
        origin_preset="Koordinat Kustom",
        origin_lat=float(parsed["lat"]),
        origin_lon=float(parsed["lon"]),
        target_shelter_id=target_shelter or "Otomatis Terdekat",
        congestion_factor=float(congestion_factor if congestion_factor is not None else 1.2),
        block_zone=bool(blk_on),
        blocked_lat=blk_lat,
        blocked_lon=blk_lon,
        blocked_radius_m=float(blk_rad if blk_rad is not None else 250.0),
        free_address_query="",
    )
    acc_txt = f" (±{parsed['accuracy_m']:.0f} m)" if parsed.get("accuracy_m") is not None else ""
    prefix = f"**Lokasi Saat Ini Terdeteksi:** `{lat:.5f}, {lon:.5f}`{acc_txt}\n\n"
    return "", "Koordinat Kustom", lat, lon, out["map_html"], prefix + out["summary_md"], out["alternatives"]
