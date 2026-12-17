"""Banda Aceh location resolver supporting GPS coordinates, local OSM street search, and Nominatim."""

from __future__ import annotations

import json
import re
import urllib.parse
import urllib.request
from typing import Any, Dict, List, Optional, Tuple

from src.data_loader import DANGER_POINTS, SHELTERS
from src.osm_router import get_cached_banda_aceh_graph

_LAT_LON_RE = re.compile(r"^\s*(-?\d+(?:\.\d+)?)\s*[,;\s]\s*(-?\d+(?:\.\d+)?)\s*$")
_BANDA_ACEH_LAT_RANGE = (5.40, 5.70)
_BANDA_ACEH_LON_RANGE = (95.15, 95.50)

_STREET_INDEX_CACHE: Optional[List[Tuple[str, str, float, float]]] = None


def _within_banda_aceh(lat: float, lon: float) -> bool:
    return (
        _BANDA_ACEH_LAT_RANGE[0] <= lat <= _BANDA_ACEH_LAT_RANGE[1]
        and _BANDA_ACEH_LON_RANGE[0] <= lon <= _BANDA_ACEH_LON_RANGE[1]
    )


def _get_street_index() -> List[Tuple[str, str, float, float]]:
    """Build an in-memory offline street index from the cached 25k-node Banda Aceh OSM graph."""
    global _STREET_INDEX_CACHE
    if _STREET_INDEX_CACHE is not None:
        return _STREET_INDEX_CACHE

    buckets: Dict[str, Tuple[str, float, float, int]] = {}
    graph = get_cached_banda_aceh_graph()
    for u, v, _, data in graph.edges(keys=True, data=True):
        raw_name = data.get("name")
        names = raw_name if isinstance(raw_name, list) else ([raw_name] if raw_name else [])
        mid_lat = 0.5 * (float(graph.nodes[u]["y"]) + float(graph.nodes[v]["y"]))
        mid_lon = 0.5 * (float(graph.nodes[u]["x"]) + float(graph.nodes[v]["x"]))
        for nm in names:
            clean = str(nm).strip()
            if not clean:
                continue
            key = clean.lower()
            if key not in buckets:
                buckets[key] = (clean, mid_lat, mid_lon, 1)
            else:
                orig, sum_lat, sum_lon, cnt = buckets[key]
                buckets[key] = (orig, sum_lat + mid_lat, sum_lon + mid_lon, cnt + 1)

    _STREET_INDEX_CACHE = [
        (key, orig, round(sum_lat / cnt, 6), round(sum_lon / cnt, 6))
        for key, (orig, sum_lat, sum_lon, cnt) in sorted(buckets.items())
    ]
    return _STREET_INDEX_CACHE


def list_known_banda_aceh_locations() -> List[str]:
    """Return preset location labels for dropdowns and autocomplete hints."""
    presets = [f"{loc.id} ({loc.name})" for loc in DANGER_POINTS]
    shelters = [f"{sh.id} ({sh.name})" for sh in SHELTERS]
    return presets + shelters


def resolve_banda_aceh_location(
    raw_query: str,
    *,
    allow_network: bool = True,
    timeout: float = 4.0,
) -> Dict[str, Any]:
    """Resolve user input (GPS coordinates, preset ID, street name, or landmark) within Banda Aceh."""
    cleaned = (raw_query or "").strip()
    if not cleaned:
        return {"ok": False, "error": "Masukkan nama jalan, lokasi, atau koordinat GPS (lat, lon)."}

    # 1. Direct GPS coordinate parsing
    coord_match = _LAT_LON_RE.match(cleaned)
    if coord_match:
        lat = float(coord_match.group(1))
        lon = float(coord_match.group(2))
        if not _within_banda_aceh(lat, lon):
            return {
                "ok": False,
                "error": (
                    f"Koordinat ({lat:.4f}, {lon:.4f}) berada di luar wilayah operasional "
                    "Banda Aceh / Aceh Besar (Lat 5.40–5.70, Lon 95.15–95.50)."
                ),
            }
        return {
            "ok": True,
            "lat": round(lat, 6),
            "lon": round(lon, 6),
            "display_name": f"GPS ({lat:.5f}, {lon:.5f})",
            "source": "gps_coordinates",
        }

    lowered = cleaned.lower()
    normalized_id = re.sub(r"\s+", "_", lowered)

    # 2. Known Banda Aceh coastal danger zones & shelters
    for loc in (*DANGER_POINTS, *SHELTERS):
        if (
            lowered == loc.id.lower()
            or normalized_id == loc.id.lower()
            or lowered in loc.name.lower()
            or loc.id.lower().replace("_", " ") in lowered
        ):
            return {
                "ok": True,
                "lat": loc.lat,
                "lon": loc.lon,
                "display_name": loc.name,
                "source": "bpbd_known_location",
            }

    # 3. Offline local OpenStreetMap street index
    tokens = [tok for tok in re.split(r"[\s,]+", lowered) if tok not in {"jl", "jalan", "jln", "di"}]
    street_index = _get_street_index()
    best_match = None
    for key, display, lat, lon in street_index:
        if lowered in key:
            best_match = (display, lat, lon)
            break
        if tokens and all(tok in key for tok in tokens):
            best_match = (display, lat, lon)
            break

    if best_match is not None:
        display, lat, lon = best_match
        return {
            "ok": True,
            "lat": lat,
            "lon": lon,
            "display_name": f"{display}, Banda Aceh",
            "source": "osm_local_street",
        }

    # 4. Online OpenStreetMap Nominatim restricted to Banda Aceh
    if allow_network:
        try:
            params = urllib.parse.urlencode(
                {
                    "q": f"{cleaned}, Banda Aceh, Indonesia",
                    "format": "json",
                    "limit": 1,
                    "viewbox": "95.24,5.48,95.43,5.63",
                    "bounded": 1,
                }
            )
            url = f"https://nominatim.openstreetmap.org/search?{params}"
            req = urllib.request.Request(url, headers={"User-Agent": "BPBD-BandaAceh-EmergencyDSS/1.0"})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                items = json.loads(resp.read().decode("utf-8"))
            if items:
                lat = float(items[0]["lat"])
                lon = float(items[0]["lon"])
                if _within_banda_aceh(lat, lon):
                    return {
                        "ok": True,
                        "lat": round(lat, 6),
                        "lon": round(lon, 6),
                        "display_name": str(items[0].get("display_name", cleaned)),
                        "source": "nominatim_osm",
                    }
        except Exception:
            pass

    return {
        "ok": False,
        "error": (
            f"Lokasi '{cleaned}' tidak ditemukan di indeks jalan Banda Aceh maupun geocoder. "
            "Coba nama jalan utama (mis. 'Sultan Iskandar Muda', 'Teuku Umar') atau koordinat '5.554, 95.317'."
        ),
    }
