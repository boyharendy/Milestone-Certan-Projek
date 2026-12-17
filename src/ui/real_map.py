"""Interactive real-world Leaflet map renderer wrapped safely inside iframe srcdoc for Gradio."""

from __future__ import annotations

import html
import json
from typing import Any, Dict, List, Optional, Sequence, Tuple

from src.ui.labels import humanize_danger_id, humanize_shelter_id, humanize_shelter_status


def _safe_json_for_script(obj: Any) -> str:
    raw = json.dumps(obj, ensure_ascii=False)
    return raw.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")


def render_real_leaflet_map(
    *,
    shelters: Sequence[Dict[str, Any]] = (),
    hazard_demands: Sequence[Dict[str, Any]] = (),
    blocked_zones: Sequence[Dict[str, Any]] = (),
    routes: Sequence[Dict[str, Any]] = (),
    origin_pin: Optional[Tuple[float, float, str]] = None,
    center: Tuple[float, float] = (5.5565, 95.3055),
    zoom: int = 13,
    height_px: int = 560,
) -> str:
    """Render an interactive Leaflet map with Esri Dark Canvas, Esri Street, OSM, & Satellite tiles."""
    payload = {
        "center": [float(center[0]), float(center[1])],
        "zoom": int(zoom),
        "shelters": [
            {
                "shelter_id": humanize_shelter_id(str(s.get("shelter_id", ""))),
                "name": str(s.get("name", "")),
                "capacity": int(s.get("capacity", 0)),
                "current_occupancy": int(s.get("current_occupancy", 0)),
                "remaining_capacity": int(s.get("remaining_capacity", 0)),
                "status": humanize_shelter_status(str(s.get("status", "OPEN"))),
                "open_flag": str(s.get("status", "OPEN")) == "OPEN",
                "lat": float(s.get("lat", 0.0)),
                "lon": float(s.get("lon", 0.0)),
            }
            for s in shelters
            if s.get("lat") and s.get("lon")
        ],
        "hazards": [
            {
                "id": humanize_danger_id(str(h.get("danger_point", h.get("id", "")))),
                "name": str(h.get("name", "")),
                "evacuee_estimate": int(h.get("evacuee_estimate", h.get("quantity", 0))),
                "lat": float(h.get("lat", 0.0)),
                "lon": float(h.get("lon", 0.0)),
            }
            for h in hazard_demands
            if h.get("lat") and h.get("lon")
        ],
        "blocked": [
            {
                "label": str(b.get("label", "Blokade Jalan")),
                "reason": str(b.get("reason", "")),
                "radius_m": float(b.get("radius_m", 250.0)),
                "lat": float(b.get("lat", 0.0)),
                "lon": float(b.get("lon", 0.0)),
            }
            for b in blocked_zones
            if b.get("lat") and b.get("lon")
        ],
        "routes": [
            {
                "label": str(r.get("label", "Rute Evakuasi")),
                "color": str(r.get("color", "#3B82F6")),
                "polyline": [[float(pt[0]), float(pt[1])] for pt in (r.get("polyline") or ())],
            }
            for r in routes
            if len(r.get("polyline") or ()) >= 2
        ],
        "origin": (
            {"lat": float(origin_pin[0]), "lon": float(origin_pin[1]), "label": str(origin_pin[2])}
            if origin_pin is not None
            else None
        ),
    }
    json_blob = _safe_json_for_script(payload)

    doc = f"""<!doctype html>
<html lang="id">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<meta name="color-scheme" content="dark"/>
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" crossorigin=""/>
<style>
  html, body, #map {{
    margin: 0; padding: 0; width: 100%; height: 100%;
    background: #0d1f31; color: #f3f7fc;
    font-family: "Segoe UI Variable Text", "Segoe UI", system-ui, sans-serif; font-size: 13px;
  }}
  .leaflet-container {{ background: #0d1f31; font: inherit; }}
  /* Quiet glass for every map overlay: dim tint over the tiles, hairline, soft shadow, no gloss. */
  .glass, .legend, .coord-hud, .leaflet-control-layers, .leaflet-bar, .leaflet-control-attribution,
  .leaflet-popup-content-wrapper {{
    border: 1px solid rgba(255, 255, 255, .1) !important;
    background: rgba(10, 15, 24, .62) !important;
    box-shadow: 0 8px 24px -14px rgba(0, 0, 0, .6) !important;
    -webkit-backdrop-filter: blur(20px) saturate(130%); backdrop-filter: blur(20px) saturate(130%);
    color: #eef4fa !important;
  }}
  .leaflet-popup-tip {{ background: rgba(14, 20, 30, .9) !important; box-shadow: none !important; }}
  .leaflet-popup-content-wrapper {{ border-radius: 14px !important; }}
  .leaflet-popup-content {{ font-size: 13.5px; line-height: 1.55; }}
  .leaflet-popup-content strong {{ color: #fff; }}
  .leaflet-container a.leaflet-popup-close-button {{ color: #c3d0de; }}
  .leaflet-control-layers {{ border-radius: 13px !important; }}
  .leaflet-control-layers-toggle {{ background-color: transparent !important; filter: invert(1) brightness(1.4); }}
  .leaflet-control-layers-expanded {{ padding: 9px 13px; }}
  .leaflet-control-layers label {{ color: #eef4fa; font-size: 13px; }}
  .leaflet-control-layers-separator {{ border-top-color: #ffffff1f !important; }}
  .leaflet-bar {{ border-radius: 13px !important; overflow: hidden; }}
  .leaflet-bar a {{
    background: transparent !important; color: #eef4fa !important; border: none !important;
    border-bottom: 1px solid rgba(255, 255, 255, .08) !important; width: 32px !important; height: 32px !important; line-height: 32px !important;
    transition: background-color .15s, color .15s;
  }}
  .leaflet-bar a:last-child {{ border-bottom: none !important; }}
  .leaflet-bar a:hover, .leaflet-bar a:focus {{ background: rgba(255, 255, 255, .08) !important; color: #8ae6ff !important; }}
  .leaflet-control-attribution {{ border-radius: 11px 0 0 0 !important; padding: 2px 9px !important; font-size: 11px; color: #cdd7e3 !important; }}
  .leaflet-control-attribution a {{ color: #9fe6ff !important; }}
  .legend {{
    position: absolute; top: 12px; left: 12px; z-index: 900; display: flex; gap: 14px; align-items: center;
    padding: 8px 13px; border-radius: 13px; font-size: 12.5px; font-weight: 600;
  }}
  .legend span {{ display: inline-flex; gap: 7px; align-items: center; white-space: nowrap; }}
  .legend i {{ width: 8px; height: 8px; border-radius: 50%; display: inline-block; box-shadow: 0 0 5px currentColor; }}
  .coord-hud {{
    position: absolute; bottom: 26px; left: 12px; z-index: 900; max-width: calc(100% - 24px);
    padding: 7px 12px; border-radius: 12px; font-size: 12.5px; font-weight: 500; font-variant-numeric: tabular-nums;
  }}
  .offline {{ position: absolute; inset: 0; display: flex; flex-direction: column; }}
  .offline svg {{ flex: 1; width: 100%; height: 100%; }}
  .offline .note {{ position: absolute; bottom: 10px; right: 10px; background: #2a2114d9; border: 1px solid #ffca7b45; backdrop-filter: blur(12px); color: #ffca7b; padding: 6px 10px; border-radius: 10px; font-size: 12px; }}
  @media (max-width: 520px) {{ .legend {{ font-size: 10px; gap: 8px; top: 6px; left: 6px; padding: 5px 8px; }} .coord-hud {{ display: none; }} }}
</style>
</head>
<body>
<div id="map" role="region" aria-label="Peta operasional Banda Aceh"></div>
<div class="legend" aria-hidden="true"><span><i style="background:#58d9ff;color:#58d9ff"></i>Asal</span><span><i style="background:#63e5c2;color:#63e5c2"></i>Shelter</span><span id="lg-block" style="display:none"><i style="background:#ff9a83;color:#ff9a83"></i>Blokade</span><span id="lg-route" style="display:none"><i style="background:#ffca7b;color:#ffca7b"></i>Rute</span></div>
<div id="hud" class="coord-hud">Klik peta untuk melihat koordinat GPS</div>
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js" crossorigin=""></script>
<script>
(function() {{
  const DATA = {json_blob};
  function esc(v) {{
    return String(v == null ? "" : v)
      .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;").replace(/'/g, "&#39;");
  }}
  if (DATA.blocked.length) document.getElementById("lg-block").style.display = "inline-flex";
  if (DATA.routes.length) document.getElementById("lg-route").style.display = "inline-flex";

  function drawOffline() {{
    // Local fallback map: plots shelters, origins, blockades and routes from server data, no tiles needed.
    const pts = [];
    DATA.shelters.forEach(s => pts.push([s.lat, s.lon]));
    DATA.hazards.forEach(h => pts.push([h.lat, h.lon]));
    DATA.blocked.forEach(b => pts.push([b.lat, b.lon]));
    DATA.routes.forEach(r => r.polyline.forEach(p => pts.push(p)));
    if (DATA.origin) pts.push([DATA.origin.lat, DATA.origin.lon]);
    if (!pts.length) pts.push(DATA.center);
    let minLat = Math.min(...pts.map(p => p[0])), maxLat = Math.max(...pts.map(p => p[0]));
    let minLon = Math.min(...pts.map(p => p[1])), maxLon = Math.max(...pts.map(p => p[1]));
    const padLat = Math.max(0.004, (maxLat - minLat) * 0.12), padLon = Math.max(0.004, (maxLon - minLon) * 0.12);
    minLat -= padLat; maxLat += padLat; minLon -= padLon; maxLon += padLon;
    const W = 1000, H = 620;
    const X = lon => ((lon - minLon) / (maxLon - minLon)) * W;
    const Y = lat => H - ((lat - minLat) / (maxLat - minLat)) * H;
    const mPerDegLat = 111320;
    let svg = '<svg viewBox="0 0 ' + W + ' ' + H + '" preserveAspectRatio="xMidYMid meet" role="img" aria-label="Peta lokal cadangan">';
    svg += '<rect width="' + W + '" height="' + H + '" fill="#0d1f31"/>';
    for (let i = 1; i < 10; i++) svg += '<line x1="' + (i * W / 10) + '" y1="0" x2="' + (i * W / 10) + '" y2="' + H + '" stroke="#c4deff10"/>';
    for (let i = 1; i < 6; i++) svg += '<line x1="0" y1="' + (i * H / 6) + '" x2="' + W + '" y2="' + (i * H / 6) + '" stroke="#c4deff10"/>';
    DATA.routes.forEach(r => {{
      svg += '<polyline fill="none" stroke="' + esc(r.color || "#58d9ff") + '" stroke-width="5" stroke-linecap="round" stroke-linejoin="round" points="' +
        r.polyline.map(p => X(p[1]).toFixed(1) + "," + Y(p[0]).toFixed(1)).join(" ") + '"/>';
    }});
    DATA.blocked.forEach(b => {{
      const rPx = Math.max(10, (b.radius_m / mPerDegLat) / (maxLat - minLat) * H);
      svg += '<circle cx="' + X(b.lon) + '" cy="' + Y(b.lat) + '" r="' + rPx + '" fill="#ff9a8333" stroke="#ff9a83" stroke-dasharray="6 4" stroke-width="2"/>';
    }});
    DATA.shelters.forEach(s => {{
      svg += '<circle cx="' + X(s.lon) + '" cy="' + Y(s.lat) + '" r="9" fill="' + (s.open_flag ? "#63e5c2" : "#ffca7b") + '" stroke="#0d1929" stroke-width="3"/>';
      svg += '<text x="' + X(s.lon) + '" y="' + (Y(s.lat) - 15) + '" text-anchor="middle" fill="#f1f8ff" font-size="17" font-weight="600" paint-order="stroke" stroke="#0d1929" stroke-width="5">' + esc(s.shelter_id) + '</text>';
    }});
    DATA.hazards.forEach(h => {{
      svg += '<circle cx="' + X(h.lon) + '" cy="' + Y(h.lat) + '" r="8" fill="#58d9ff" stroke="#0d1929" stroke-width="3"/>';
      svg += '<text x="' + X(h.lon) + '" y="' + (Y(h.lat) - 14) + '" text-anchor="middle" fill="#dbe6f1" font-size="15" paint-order="stroke" stroke="#0d1929" stroke-width="5">' + esc(h.id) + '</text>';
    }});
    if (DATA.origin) svg += '<circle cx="' + X(DATA.origin.lon) + '" cy="' + Y(DATA.origin.lat) + '" r="11" fill="#58d9ff" stroke="#fff" stroke-width="3"/>';
    svg += '</svg>';
    document.getElementById("map").innerHTML = '<div class="offline">' + svg +
      '<div class="note">Peta lokal cadangan · ubin peta daring tidak terjangkau</div></div>';
    document.getElementById("hud").style.display = "none";
  }}

  if (typeof L === "undefined") {{ drawOffline(); return; }}

  const darkBase = L.tileLayer("https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Base/MapServer/tile/{{z}}/{{y}}/{{x}}", {{
    maxZoom: 16, attribution: "&copy; Esri, HERE, Garmin, OpenStreetMap contributors"
  }});
  const darkRef = L.tileLayer("https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Reference/MapServer/tile/{{z}}/{{y}}/{{x}}", {{
    maxZoom: 16, attribution: ""
  }});
  const darkLayer = L.layerGroup([darkBase, darkRef]);
  const streetLayer = L.tileLayer("https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{{z}}/{{y}}/{{x}}", {{
    maxZoom: 19, attribution: "&copy; Esri World Street Map"
  }});
  const osmLayer = L.tileLayer("https://tile.openstreetmap.org/{{z}}/{{x}}/{{y}}.png", {{
    maxZoom: 19, attribution: "&copy; OpenStreetMap contributors"
  }});
  const satLayer = L.tileLayer("https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{{z}}/{{y}}/{{x}}", {{
    maxZoom: 19, attribution: "&copy; Esri World Imagery"
  }});

  let tileErrors = 0;
  darkBase.on("tileerror", () => {{ tileErrors += 1; if (tileErrors === 6 && !darkBase._tilesLoadedOnce) drawOffline(); }});
  darkBase.on("load", () => {{ darkBase._tilesLoadedOnce = true; }});

  const map = L.map("map", {{ center: DATA.center, zoom: DATA.zoom, layers: [darkLayer], zoomControl: false }});
  L.control.zoom({{ position: "topright" }}).addTo(map);
  L.control.layers({{
    "Peta Gelap": darkLayer,
    "Peta Jalan Raya Terang": streetLayer,
    "OpenStreetMap": osmLayer,
    "Citra Satelit": satLayer
  }}, null, {{ position: "topright" }}).addTo(map);

  const bounds = [];

  DATA.routes.forEach((rt) => {{
    const line = L.polyline(rt.polyline, {{
      color: rt.color || "#58d9ff", weight: 5, opacity: 0.95, lineCap: "round", lineJoin: "round"
    }}).addTo(map);
    line.bindPopup("<strong>" + esc(rt.label) + "</strong>");
    rt.polyline.forEach((pt) => bounds.push(pt));
  }});

  DATA.blocked.forEach((b) => {{
    L.circle([b.lat, b.lon], {{
      radius: b.radius_m, color: "#ff9a83", fillColor: "#ff9a83", fillOpacity: 0.2, weight: 2, dashArray: "6 4"
    }}).addTo(map).bindPopup(
      "<strong>Blokade: " + esc(b.label) + "</strong><br/>Radius: " + esc(b.radius_m) + " m<br/>Alasan: " + esc(b.reason || "-")
    );
    bounds.push([b.lat, b.lon]);
  }});

  DATA.hazards.forEach((h) => {{
    L.circleMarker([h.lat, h.lon], {{
      radius: 7, color: "#0d1929", weight: 3, fillColor: "#58d9ff", fillOpacity: 1
    }}).addTo(map).bindPopup(
      "<strong>Zona asal: " + esc(h.id) + "</strong><br/>" + esc(h.name) +
      "<br/>Estimasi pengungsi: <strong>" + esc(h.evacuee_estimate) + " jiwa</strong>"
    ).bindTooltip(esc(h.id), {{ direction: "top", offset: [0, -8] }});
    bounds.push([h.lat, h.lon]);
  }});

  DATA.shelters.forEach((s) => {{
    const isOpen = !!s.open_flag;
    L.circleMarker([s.lat, s.lon], {{
      radius: 8.5, color: "#0d1929", weight: 3, fillColor: isOpen ? "#63e5c2" : "#ffca7b", fillOpacity: 1
    }}).addTo(map).bindPopup(
      "<strong>" + esc(s.shelter_id) + "</strong> (" + esc(s.status) + ")<br/>" + esc(s.name) +
      "<br/>Terisi: " + esc(s.current_occupancy) + " / " + esc(s.capacity) +
      "<br/><strong>Sisa kapasitas: " + esc(s.remaining_capacity) + " jiwa</strong>"
    ).bindTooltip(esc(s.shelter_id), {{ direction: "top", offset: [0, -8] }});
    bounds.push([s.lat, s.lon]);
  }});

  if (DATA.origin) {{
    L.circleMarker([DATA.origin.lat, DATA.origin.lon], {{
      radius: 18, color: "#58d9ff", weight: 1.5, opacity: 0.5, fillColor: "#58d9ff", fillOpacity: 0.14
    }}).addTo(map);
    L.circleMarker([DATA.origin.lat, DATA.origin.lon], {{
      radius: 8, color: "#ffffff", weight: 2.5, fillColor: "#58d9ff", fillOpacity: 1.0
    }}).addTo(map).bindPopup("<strong>Titik asal</strong><br/>" + esc(DATA.origin.label)).openPopup();
    bounds.push([DATA.origin.lat, DATA.origin.lon]);
  }}

  if (DATA.routes.length > 0 && bounds.length >= 2) {{
    map.fitBounds(bounds, {{ padding: [28, 28], maxZoom: 15 }});
  }}

  map.on("click", function(e) {{
    const lat = e.latlng.lat.toFixed(5);
    const lon = e.latlng.lng.toFixed(5);
    document.getElementById("hud").innerHTML = "Koordinat diklik: <strong>" + lat + ", " + lon + "</strong>";
    L.popup().setLatLng(e.latlng).setContent("GPS: <strong>" + lat + ", " + lon + "</strong>").openOn(map);
  }});
}})();
</script>
</body>
</html>"""

    escaped_doc = html.escape(doc, quote=True)
    return (
        f'<iframe class="pd-map" title="Peta operasional Banda Aceh" loading="lazy" '
        f'style="width:100%;height:{int(height_px)}px;border:1px solid #c4deff21;'
        f'border-radius:19px;background:#0d1f31;display:block;" srcdoc="{escaped_doc}"></iframe>'
    )
