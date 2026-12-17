"""Live BMKG earthquake & tsunami warning feed integration for Aceh/Indonesia."""

from __future__ import annotations

import json
import urllib.request
from typing import Any, Dict, Optional

from src.data_loader import haversine_m

BMKG_AUTOGEMPA_URL = "https://data.bmkg.go.id/DataMKG/TEWS/autogempa.json"
BANDA_ACEH_CENTER = (5.5483, 95.3238)


def _parse_coordinates(raw_coords: str) -> tuple[Optional[float], Optional[float]]:
    parts = [p.strip() for p in (raw_coords or "").split(",") if p.strip()]
    if len(parts) != 2:
        return None, None
    try:
        return float(parts[0]), float(parts[1])
    except ValueError:
        return None, None


def _classify_alert(magnitude: float, distance_km: Optional[float], potensi: str, wilayah: str) -> str:
    potensi_low = (potensi or "").lower()
    wilayah_low = (wilayah or "").lower()
    near_aceh = (distance_km is not None and distance_km <= 400.0) or ("aceh" in wilayah_low)
    tsunami_possible = "tidak berpotensi" not in potensi_low and "tsunami" in potensi_low
    if tsunami_possible and (near_aceh or (distance_km is not None and distance_km <= 1000.0)):
        return "SIAGA_TSUNAMI"
    if near_aceh and magnitude >= 5.0:
        return "WASPADA"
    return "AMAN"


def parse_bmkg_payload(raw_json: Dict[str, Any]) -> Dict[str, Any]:
    """Parse BMKG `autogempa.json` response into normalized Banda Aceh risk context."""
    gempa = (raw_json.get("Infogempa") or {}).get("gempa") or {}
    lat, lon = _parse_coordinates(str(gempa.get("Coordinates", "")))
    try:
        magnitude = float(gempa.get("Magnitude", 0.0))
    except (TypeError, ValueError):
        magnitude = 0.0

    distance_km: Optional[float] = None
    if lat is not None and lon is not None:
        distance_km = round(haversine_m(BANDA_ACEH_CENTER[0], BANDA_ACEH_CENTER[1], lat, lon) / 1000.0, 1)

    potensi = str(gempa.get("Potensi", "")).strip()
    wilayah = str(gempa.get("Wilayah", "")).strip()
    alert_level = _classify_alert(magnitude, distance_km, potensi, wilayah)

    return {
        "ok": True,
        "source": "bmkg_tews_live",
        "tanggal": str(gempa.get("Tanggal", "")).strip(),
        "jam": str(gempa.get("Jam", "")).strip(),
        "magnitude": magnitude,
        "kedalaman": str(gempa.get("Kedalaman", "")).strip(),
        "lat": lat,
        "lon": lon,
        "lintang": str(gempa.get("Lintang", "")).strip(),
        "bujur": str(gempa.get("Bujur", "")).strip(),
        "wilayah": wilayah,
        "potensi": potensi,
        "dirasakan": str(gempa.get("Dirasakan", "")).strip(),
        "distance_to_banda_aceh_km": distance_km,
        "aceh_alert_level": alert_level,
    }


def fetch_latest_bmkg_earthquake(timeout: float = 5.0) -> Dict[str, Any]:
    """Fetch latest earthquake data from official BMKG TEWS endpoint with offline fallback."""
    try:
        req = urllib.request.Request(
            BMKG_AUTOGEMPA_URL,
            headers={"User-Agent": "BPBD-Banda-Aceh-Pusdalops/1.0"},
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        return parse_bmkg_payload(payload)
    except Exception as exc:
        return {
            "ok": False,
            "source": "bmkg_offline_fallback",
            "error_message": f"Feed live BMKG tidak dapat dijangkau: {exc}",
            "aceh_alert_level": "TIDAK_TERHUBUNG",
            "distance_to_banda_aceh_km": None,
            "magnitude": None,
            "wilayah": "Koneksi BMKG tidak tersedia",
            "potensi": "Gunakan pemantauan radio/Pusdalops internal BPBD",
        }
