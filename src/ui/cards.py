"""Header, rail, home and status renderers for the Pusdalops BPBD Banda Aceh dashboard."""

from __future__ import annotations

import html
from typing import Any, Dict, Optional, Sequence

from src.ui.icons import icon_svg
from src.ui.labels import humanize_bmkg_alert

MCP_TOOL_METADATA: tuple[tuple[str, str], ...] = (
    ("cari_dokumen_sop", "Pencarian Dokumen & SOP"),
    ("cek_status_shelter", "Pantau Kapasitas Shelter"),
    ("cek_armada_evakuasi", "Cek Armada Evakuasi"),
    ("hitung_rute_evakuasi", "Analisis Rute Graf Darurat"),
    ("hitung_rute_osm_riil", "Navigasi Jalan Raya OSM"),
    ("optimasi_alokasi_armada", "Optimasi Alokasi Armada"),
    ("catat_penugasan_evakuasi", "Catat Penugasan Armada"),
    ("cek_log_penugasan", "Audit Log Penugasan"),
    ("cek_gempa_bmkg_live", "Monitor Gempa BMKG"),
)

LOGO_HTML = f'<div class="pd-logo" aria-hidden="true">{icon_svg("logo", 30)}</div>'
AVATAR_HTML = '<div class="pd-avatar" title="Operator Pusdalops">OP</div>'

# Backward-compatible alias (older layouts rendered a text brand block in the sidebar).
BRAND_HEADER_HTML = LOGO_HTML

QUICK_PROMPTS: tuple[tuple[str, str], ...] = (
    ("Kriteria SOP TES", "Jelaskan kriteria teknis lokasi dan kapasitas Tempat Evakuasi Sementara tsunami sesuai pedoman resmi beserta sitasinya."),
    ("Gempa & Shelter", "Cek status gempa BMKG terkini, daftar shelter terbuka di Banda Aceh, armada READY, serta hitung optimasi alokasi evakuasi."),
    ("Rute Terblokir", "Hitung rute evakuasi teraman dari Pelabuhan Ulee Lheue ke shelter dengan mempertimbangkan ruas jalan terblokir."),
    ("Penugasan Armada", "Tugaskan 1 armada READY untuk 150 pengungsi dari Peunayong ke Museum Tsunami Aceh dan catat penugasannya."),
    ("Uji Luar Domain", "Berapa harga emas Antam hari ini dan resep soto Betawi yang enak?"),
)

QUICK_PROMPT_HINTS: dict[str, str] = {
    "Kriteria SOP TES": "Cari kriteria lokasi dan kapasitas TES.",
    "Gempa & Shelter": "Lihat status gempa dan kapasitas shelter.",
    "Rute Terblokir": "Tinjau rute dengan blokade jalan.",
    "Penugasan Armada": "Ajukan penugasan untuk 150 pengungsi.",
    "Uji Luar Domain": "Lihat respons di luar topik kebencanaan.",
}

# Three shortcuts shown on the home screen; all five stay reachable from the Skenario dialog.
HOME_QUICK_INDEXES: tuple[int, ...] = (0, 2, 3)

# The home shortcuts are short capsules; the longer hint shows as a tooltip on hover or keyboard focus.
HOME_QUICK_LABELS: dict[int, str] = {0: "Kriteria TES", 2: "Rute terblokir", 3: "Tugaskan armada"}


def home_quick_tips() -> dict[str, str]:
    """Tooltip text for each home capsule, keyed by its elem_id (quick-0, quick-1, ...)."""
    return {
        f"quick-{n}": QUICK_PROMPT_HINTS.get(QUICK_PROMPTS[i][0], "")
        for n, i in enumerate(HOME_QUICK_INDEXES)
    }

NAV_PAGES: tuple[tuple[str, str, str], ...] = (
    ("cmd", "Pusat Komando", "Asisten Cerdas & Penalaran"),
    ("map", "Peta & Rute", "Navigasi Peta & Optimasi Armada"),
    ("kb", "Basis Pengetahuan", "Basis Pengetahuan Kebencanaan"),
    ("ops", "Operasional & Log", "Pemantauan Operasional & Lapangan"),
)

EMPTY_CHATBOT_PLACEHOLDER = "Percakapan akan muncul di sini."


def quick_prompt_button_text(label: str) -> str:
    """Two-line button text: bold title line plus a short description (styled via ::first-line)."""
    hint = QUICK_PROMPT_HINTS.get(label, "")
    return f"{label}\n{hint}" if hint else label


def render_welcome_html(orb_url: str) -> str:
    """Centred home: the animated orb and one headline (decorative orb, empty alt).

    The canvas draws the orb's liquid waves with WebGL (liquid.py); the image under it is the
    fallback when WebGL is missing, and the texture the shader animates.
    """
    src = html.escape(orb_url, quote=True)
    return (
        '<div class="pd-welcome">'
        '<div class="pd-orb-wrap" aria-hidden="true">'
        f'<img class="orb" src="{src}" alt="" width="185" height="185" decoding="async"/>'
        '<canvas class="pd-orb-gl" width="370" height="370"></canvas>'
        "</div>"
        "<h1>Apa yang bisa saya bantu?</h1>"
        "</div>"
    )


def _esc(value: Any) -> str:
    return html.escape(str(value if value is not None else ""), quote=True)


def _fmt_int(value: int) -> str:
    return f"{int(value):,}".replace(",", ".")


def _fmt_num(value: float, decimals: int = 1) -> str:
    return f"{float(value):,.{decimals}f}".replace(",", "_").replace(".", ",").replace("_", ".")


def render_top_breadcrumb_and_pills(
    *,
    section_title: str,
    bmkg: Dict[str, Any],
    shelters: Sequence[Dict[str, Any]],
    fleet: Sequence[Dict[str, Any]],
    corpus_count: int,
    mcp_connected: bool,
) -> str:
    """Render the frame header: brand / page crumb, live MCP status and the honest simulation pill."""
    total_rem = sum(int(s.get("remaining_capacity", 0)) for s in shelters)
    ready_fleet = sum(1 for f in fleet if f.get("status") == "READY")
    alert = humanize_bmkg_alert(str(bmkg.get("aceh_alert_level") or "TIDAK_TERHUBUNG"))
    if mcp_connected:
        conn = '<span class="pd-conn good" role="status"><span class="dot"></span><span class="pd-conn-label">MCP terhubung</span></span>'
    else:
        conn = '<span class="pd-conn warn" role="status"><span class="dot"></span><span class="pd-conn-label">MCP belum terhubung</span></span>'
    sim_title = (
        f"Data operasional dari basis data simulasi kelompok: sisa kapasitas shelter {_fmt_int(total_rem)} jiwa, "
        f"armada siap {ready_fleet}/{len(fleet)}, status BMKG {alert}, {_fmt_int(corpus_count)} segmen dokumen."
    )
    return f"""
    <div class="pd-head">
      <div class="pd-crumbs">
        <span class="pd-brand">BPBD Banda Aceh</span>
        <span class="pd-sep" aria-hidden="true">/</span>
        <span class="pd-crumb" aria-current="page">{_esc(section_title)}</span>
      </div>
      <div class="pd-head-right">
        {conn}
        <span class="pd-head-div" aria-hidden="true"></span>
        <span class="pd-pill" title="{_esc(sim_title)}">{icon_svg("shield", 18)}Mode simulasi</span>
      </div>
    </div>
    """.strip()


def render_header_kpi_strip(
    *,
    bmkg: Dict[str, Any],
    shelters: Sequence[Dict[str, Any]],
    fleet: Sequence[Dict[str, Any]],
    corpus_count: int,
    mcp_connected: bool,
    section_title: str = "Pusat Komando",
) -> str:
    """Backward-compatible wrapper for top operational header."""
    return render_top_breadcrumb_and_pills(
        section_title=section_title,
        bmkg=bmkg,
        shelters=shelters,
        fleet=fleet,
        corpus_count=corpus_count,
        mcp_connected=mcp_connected,
    )


def render_sidebar_footer_html(
    *,
    mcp_connected: bool,
    bmkg: Dict[str, Any],
    hitl_enabled: bool = True,
) -> str:
    """Render quiet subsystem connectivity footer at bottom of navigation rail."""
    alert = humanize_bmkg_alert(str(bmkg.get("aceh_alert_level") or "TIDAK_TERHUBUNG"))
    mcp_txt = "Layanan MCP Aktif" if mcp_connected else "Layanan MCP Siaga"
    hitl_txt = "Izin Operator Aktif" if hitl_enabled else "Eksekusi Otomatis"
    dot_cls = "dot-ok" if mcp_connected else "dot-muted"
    return f"""
    <div class="sidebar-footer-quiet">
      <div class="sf-row"><span class="{dot_cls}"></span><span>{_esc(mcp_txt)}</span></div>
      <div class="sf-row"><span class="dot-sky"></span><span>{_esc(hitl_txt)}</span></div>
    </div>
    """.strip()


def render_command_summary_card_html(snap: Dict[str, Any]) -> str:
    """Render real SQLite shelter capacity, fleet readiness, and blockade status summary."""
    shelters = snap.get("shelters") or []
    fleet = snap.get("fleet") or []
    blocked = snap.get("blocked_zones") or []
    bmkg = snap.get("bmkg") or {}

    total_cap = max(1, sum(int(s.get("capacity", 0)) for s in shelters))
    total_occ = sum(int(s.get("current_occupancy", 0)) for s in shelters)
    total_rem = sum(int(s.get("remaining_capacity", 0)) for s in shelters)
    occ_pct = min(100.0, round((total_occ / total_cap) * 100.0, 1))
    open_cnt = sum(1 for s in shelters if s.get("status") == "OPEN")

    ready_units = [f for f in fleet if f.get("status") == "READY"]
    ready_cap = sum(int(f.get("capacity", 0)) for f in ready_units)
    alert = humanize_bmkg_alert(str(bmkg.get("aceh_alert_level") or "TIDAK_TERHUBUNG"))

    return f"""
    <div class="ink-card">
      <div class="card-head-row" style="align-items:center;margin-bottom:4px;">
        <div>
          <div class="card-heading">Kapasitas Shelter &amp; Armada</div>
          <div class="card-sub">Data operasional langsung dari basis data Pusdalops</div>
        </div>
        <span class="badge-sky mono-metric">{len(blocked)} Blokade Aktif</span>
      </div>
      <div class="metrics-3col">
        <div>
          <div class="metric-cell-label">Kapasitas Tersedia</div>
          <div class="metric-hero-val mono-metric">{_fmt_int(total_rem)} <span class="metric-unit">jiwa</span></div>
          <div class="card-sub">{open_cnt} dari {len(shelters)} shelter terbuka</div>
        </div>
        <div>
          <div class="metric-cell-label">Armada Siap Tugas</div>
          <div class="metric-hero-val mono-metric">{len(ready_units)}/{len(fleet)} <span class="metric-unit">unit</span></div>
          <div class="card-sub">Daya angkut {_fmt_int(ready_cap)} jiwa</div>
        </div>
        <div>
          <div class="metric-cell-label">Status Wilayah Aceh</div>
          <div class="metric-hero-val" style="font-size:1.25rem;">{_esc(alert)}</div>
          <div class="card-sub">Okupansi shelter {_fmt_num(occ_pct)}%</div>
        </div>
      </div>
      <div class="progress-track" title="Keterisian shelter {_fmt_num(occ_pct)}%">
        <div class="progress-fill" style="width:{occ_pct}%;"></div>
      </div>
    </div>
    """.strip()


def render_featured_agent_card_html(mcp_connected: bool = True) -> str:
    """Render calm assistant readiness summary without decorative chrome or fake ratings."""
    dot_cls = "dot-ok" if mcp_connected else "dot-muted"
    status_txt = "Siap menerima kueri" if mcp_connected else "Menunggu sinkronisasi alat"
    return f"""
    <div class="ink-card">
      <div style="display:flex;align-items:flex-start;gap:12px;">
        <div class="ink-icon-box" aria-hidden="true">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">
            <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>
            <path d="m9 12 2 2 4-4"/>
          </svg>
        </div>
        <div style="flex:1;min-width:0;">
          <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;">
            <span class="card-heading">Asisten Cerdas Pusdalops PB</span>
            <span class="badge-sky" style="gap:8px;"><span class="{dot_cls}"></span>{_esc(status_txt)}</span>
          </div>
          <div class="card-desc" style="margin-top:8px;">
            Orkestrasi 9 modul FastMCP, pencarian korpus Hybrid RAG, dan perutean OSM Banda Aceh.
          </div>
          <div class="card-sub mono-metric" style="margin-top:8px;">
            25.497 simpul jalan · 1.616 segmen dokumen · Persetujuan operator aktif
          </div>
        </div>
      </div>
    </div>
    """.strip()


def render_mcp_tool_status_html(
    tool_states: Optional[Dict[str, str]] = None,
    *,
    mcp_connected: bool = True,
    llm_label: str = "Agen ReAct Gemini",
    tool_details: Optional[Dict[str, str]] = None,
) -> str:
    """Render the live status of all nine MCP tools (name left, state + latency right)."""
    states = tool_states or {}
    details = tool_details or {}
    state_meta = {
        "idle": ("Siaga", "dot-muted", ""),
        "running": ("Berjalan", "dot-sky", "is-running"),
        "success": ("Selesai", "dot-ok", "is-success"),
        "error": ("Koreksi", "dot-err", "is-error"),
        "awaiting_confirmation": ("Menunggu izin", "dot-warn", "is-waiting"),
        "cancelled": ("Ditolak Operator", "dot-warn", "is-cancelled"),
    }

    rows = []
    used = 0
    running_label = ""
    for tool_id, human_label in MCP_TOOL_METADATA:
        st = states.get(tool_id, "idle")
        lbl, dot_cls, pill_cls = state_meta.get(st, ("Siaga", "dot-muted", ""))
        if st == "idle" and not mcp_connected:
            lbl, dot_cls, pill_cls = "Offline", "dot-warn", "is-offline"
        if st != "idle":
            used += 1
        if st == "running":
            running_label = human_label
        detail = str(details.get(tool_id, "") or "")
        state_text = lbl if st == "idle" or not detail or detail.lower() in lbl.lower() else f"{lbl} · {detail}"
        rows.append(
            f'<div class="tool-list-item {pill_cls}" role="listitem" data-tool-id="{_esc(tool_id)}" data-state="{_esc(st)}" '
            f'title="{_esc(human_label)}: {_esc(state_text)}">'
            f'<span class="tool-status-dot {dot_cls}" aria-hidden="true"></span>'
            f'<span class="tool-text"><span class="tool-human-name">{_esc(human_label)}</span>'
            f'<span class="tool-state-label">{_esc(state_text)}</span></span>'
            f"</div>"
        )

    conn_label = "MCP terhubung" if mcp_connected else "MCP belum terhubung"
    if running_label:
        activity_html = f'<div class="tool-activity is-live" aria-live="polite">Sedang memanggil: <strong>{_esc(running_label)}</strong></div>'
    elif used:
        activity_html = f'<div class="tool-activity">{used} alat dipanggil pada kueri terakhir · {_esc(llm_label)}</div>'
    else:
        activity_html = f'<div class="tool-activity">Semua alat siaga · {_esc(conn_label)}</div>'

    return (
        f'<div class="pd-mcp">{activity_html}'
        f'<div class="tool-list-grid" role="list" aria-label="Status 9 alat MCP">{"".join(rows)}</div></div>'
    )
