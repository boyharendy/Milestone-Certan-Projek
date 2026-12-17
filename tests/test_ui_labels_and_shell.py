"""Tests enforcing human-readable labels (zero raw underscores) and the Pusdalops dark shell."""

from __future__ import annotations

from pathlib import Path


def test_humanize_labels_remove_all_underscores_for_ui():
    from src.ui.labels import (
        format_citation_tag,
        humanize_danger_id,
        humanize_doc_type,
        humanize_fleet_status,
        humanize_shelter_id,
        humanize_shelter_status,
        humanize_tool_name,
        humanize_truck_label,
    )

    for fn, inputs in (
        (humanize_tool_name, ("cari_dokumen_sop", "hitung_rute_osm_riil", "catat_penugasan_evakuasi")),
        (humanize_shelter_id, ("Escape_Building_Lambung", "TDMRC_Ulee_Lheue", "Museum_Tsunami", "Dataran_Tinggi_Mata_Ie")),
        (humanize_danger_id, ("Ulee_Lheue", "Cut_Mutia", "Gampong_Pande")),
        (humanize_doc_type, ("Regulasi_Hukum", "SOP_Operasional", "Pedoman_Teknis")),
        (humanize_truck_label, ("Truck_0", "Truck_4")),
        (humanize_fleet_status, ("READY", "DEPLOYED", "MAINTENANCE")),
        (humanize_shelter_status, ("OPEN", "FULL", "CLOSED")),
    ):
        for raw in inputs:
            lbl = fn(raw)
            assert "_" not in lbl, f"Underscore tersisa pada label '{raw}' -> '{lbl}'"
            assert len(lbl) > 2

    cite = format_citation_tag("Perencanaan_TES_Tsunami.pdf", 37)
    assert "Hal. 37" in cite
    assert "_" not in cite


def test_components_render_humanized_labels_without_truncation_or_underscores():
    from src.ui.components import (
        render_mcp_tool_status_html,
        render_reasoning_trace_html,
        render_shelter_fleet_cards_html,
    )

    mcp_html = render_mcp_tool_status_html({"cari_dokumen_sop": "success"}, mcp_connected=True)
    assert "Pencarian Dokumen &amp; SOP" in mcp_html
    assert "Navigasi Jalan Raya OSM" in mcp_html
    assert 'data-tool-id="cari_dokumen_sop"' in mcp_html
    assert "tool-status-dot" in mcp_html

    empty_trace_html = render_reasoning_trace_html([])
    assert "<svg" not in empty_trace_html
    assert "Jejak Penalaran" in empty_trace_html
    assert "Belum ada aktivitas penalaran" in empty_trace_html

    trace_html = render_reasoning_trace_html(
        [
            {
                "step_number": 1,
                "thought": "Memeriksa kapasitas shelter terbuka.",
                "action": "cek_status_shelter",
                "action_input": {},
                "observation": {"ok": True},
                "ok": True,
                "self_correction": False,
                "latency_ms": 18.2,
            }
        ]
    )
    assert "Pantau Kapasitas Shelter" in trace_html

    ops_html = render_shelter_fleet_cards_html(
        [
            {
                "shelter_id": "Escape_Building_Lambung",
                "name": "Gedung Evakuasi Lambung",
                "capacity": 1000,
                "current_occupancy": 250,
                "remaining_capacity": 750,
                "status": "OPEN",
            }
        ],
        [{"truck_id": "TRK-01", "unit_name": "Truk Evakuasi Hino 500 A", "capacity": 600, "status": "READY"}],
        {"ok": True, "aceh_alert_level": "SIAGA_TSUNAMI", "magnitude": 6.1, "distance_to_banda_aceh_km": 95.0},
    )
    assert "TES Gampong Lambung" in ops_html
    assert "Tersedia" in ops_html
    assert "Siap Tugas" in ops_html
    assert "Siaga Tsunami" in ops_html
    assert "Escape_Building_Lambung" not in ops_html
    assert "SIAGA_TSUNAMI" not in ops_html


def test_app_pusdalops_shell_and_clean_choice_labels(tmp_path: Path):
    """Pusdalops dark design: icon rail, centred home, chat + AI Inspector, clean labels and honest data markers."""
    from app import build_app
    from src.ui.backend_bridge import DashboardService

    service = DashboardService(db_path=tmp_path / "shell_test.db", api_key="", retriever=object())
    demo, launch_kwargs = build_app(service=service)

    assert "css" in launch_kwargs
    css = launch_kwargs["css"]
    css_low = css.lower()
    head = launch_kwargs["head"]

    # Design tokens from referensi.css (dark frame, sea-blue accent, status colours)
    for token in ("#0b0c12", "#111822", "#f3f7fc", "#9faec1", "#58d9ff", "#63e5c2", "#ffca7b"):
        assert token in css_low, f"Token desain Pusdalops {token} belum ada di CSS"
    assert "--frame-pad: 0px" in css  # full-bleed frame: no outer margin around the console
    assert "pd-aurora-drift" in css and "#pd-app::before" in css  # aurora backdrop at the bottom
    assert "linear-gradient" in css_low  # gradient surfaces
    # Typography: Plus Jakarta Sans loaded without blocking (display=swap), Segoe UI Variable as the
    # offline fallback, tabular numbers for tables
    assert "Segoe UI Variable" in css
    assert "family=Plus+Jakarta+Sans" in head and "display=swap" in head
    assert '"Plus Jakarta Sans", "Segoe UI Variable' in css
    assert "tabular-nums" in css
    assert "font-size: 34px" in css  # workspace titles
    assert "54px" in css  # main title cap
    # Layout: 92px rail, bottom nav below 901px with safe area, centred 790px home
    assert "92px" in css
    assert "max-width: 900px" in css
    assert "safe-area-inset-bottom" in css
    assert "790px" in css
    # Accessibility and stability guards
    assert ":focus-visible" in css
    assert "prefers-reduced-motion" in css
    assert "transition: all" not in css_low
    assert "-webkit-text-fill-color: transparent" not in css
    assert "justify-content: flex-start" in css
    assert "input:checked" in css
    assert ".gradio-slider input[type=\"number\"]" in css
    assert "white-space: nowrap" in css
    assert 'meta name="color-scheme" content="dark"' in head

    # Verify get_operational_snapshot accepts explicit mcp_connected from _on_page_load without TypeError
    snap_connected = service.get_operational_snapshot(skip_bmkg_network=True, mcp_connected=True)
    assert "MCP terhubung" in snap_connected["header_html"]
    assert "Mode simulasi" in snap_connected["header_html"]  # honest data-origin marker stays visible
    assert "Layanan MCP Aktif" in snap_connected["sidebar_footer_html"]
    snap_offline = service.get_operational_snapshot(skip_bmkg_network=True, mcp_connected=False)
    assert "MCP belum terhubung" in snap_offline["header_html"]
    assert "pd-stat" in snap_connected["stats_html"]
    from src.ui.cards import render_command_summary_card_html, render_featured_agent_card_html, render_mcp_tool_status_html
    from src.ui.components import render_grounding_and_citations_html, render_reasoning_trace_html

    mcp_panel = render_mcp_tool_status_html(mcp_connected=True)
    cite_idle = render_grounding_and_citations_html(None, [])
    for bad in ("▾", "•••", "★", "100% Siap", "24/7"):
        assert bad not in snap_connected["header_html"]
        assert bad not in snap_connected["sidebar_footer_html"]
        assert bad not in snap_connected["cards_html"]
        assert bad not in mcp_panel
        assert bad not in cite_idle

    summary_html = render_command_summary_card_html(snap_connected)
    assert "Kapasitas Shelter &amp; Armada" in summary_html
    assert "25.120" in summary_html or "25,120" in summary_html
    assert "!" not in summary_html and "24/7" not in summary_html

    agent_html = render_featured_agent_card_html(mcp_connected=True)
    assert "Asisten Cerdas Pusdalops PB" in agent_html
    for slop_tok in ("Live", "100% Siap", "★", "•••"):
        assert slop_tok not in agent_html

    # One Chatbot, hidden on the home screen until the first message is sent
    chatbots = [c for c in demo.blocks.values() if type(c).__name__ == "Chatbot"]
    assert len(chatbots) == 1
    assert getattr(chatbots[0], "show_label", True) is False
    assert (getattr(chatbots[0], "height", 0) or 0) >= 400
    assert getattr(chatbots[0], "visible", True) is False

    by_id = {getattr(c, "elem_id", None): c for c in demo.blocks.values() if getattr(c, "elem_id", None)}
    for required in (
        "pd-app", "pd-rail", "pd-main", "pd-header", "nav-cmd", "nav-map", "nav-kb", "nav-ops",
        "btn-rail-help", "btn-rail-settings", "view-cmd", "cmd-welcome", "cmd-quick-row", "cmd-composer",
        "cmd-workspace-row", "cmd-left-col", "cmd-right-col", "btn-toggle-inspector", "btn-close-inspector",
        "btn-scenarios", "btn-agent-settings", "modal-scenarios", "modal-agent", "modal-help",
        "citation-accordion", "reasoning-trace-accordion", "mcp-accordion", "citation-selector-dd",
        "citation-panel", "cite-jump-input", "cite-jump-btn", "hitl-panel",
        "approve-btn", "reject-btn", "agent-recovery-row", "btn-reconnect", "btn-open-kb",
        "kb-searchbar", "rag-search-btn", "kb-result-picker", "btn-ops-refresh", "btn-reset-db",
    ):
        assert required in by_id, f"elem_id {required} hilang"
    for css_hook in ("#pd-rail", "#pd-app", "#cmd-composer", "#cmd-right-col", "#cmd-chatbot", ".pd-modal"):
        assert css_hook in css

    # Home is idle on load: inspector hidden, dialogs closed, the old collapsible sidebar is gone
    assert "is-idle" in (getattr(by_id["view-cmd"], "elem_classes", None) or [])
    assert getattr(by_id["cmd-right-col"], "visible", True) is False
    for modal_id in ("modal-scenarios", "modal-agent", "modal-help"):
        assert getattr(by_id[modal_id], "visible", True) is False
    assert "app-sidebar" not in by_id and "btn-hide-sidebar" not in by_id

    # Inspector toggle keeps its contract; sidebar toggle stays importable for API compatibility
    from app import toggle_inspector_visibility, toggle_sidebar_visibility

    insp_open, col_upd = toggle_inspector_visibility(False)
    assert insp_open is True and col_upd["visible"] is True
    insp_closed, col_upd2 = toggle_inspector_visibility(True)
    assert insp_closed is False and col_upd2["visible"] is False
    collapsed, _, _ = toggle_sidebar_visibility(False)
    assert collapsed is True

    # KB view must not show 4 non-interactive filler overview cards on initial load
    html_vals = [str(getattr(c, "value", "") or "") for c in demo.blocks.values() if type(c).__name__ == "HTML"]
    joined_html = "\n".join(html_vals)
    assert "Regulasi Hukum Kebencanaan" not in joined_html
    assert "Kajian Akademik &amp; Pesisir" not in joined_html

    # Decorative orb: local asset, empty alt
    assert 'alt=""' in joined_html and "orb.png" in joined_html

    # Map: dark default layer, all four layers kept, attribution, local fallback map
    from src.ui.real_map import render_real_leaflet_map

    map_iframe = render_real_leaflet_map()
    assert "layers: [darkLayer]" in map_iframe
    for layer in ("darkLayer", "streetLayer", "osmLayer", "satLayer"):
        assert layer in map_iframe
    assert "OpenStreetMap contributors" in map_iframe
    assert "drawOffline" in map_iframe and "Peta lokal cadangan" in map_iframe
    assert "#0d1f31" in map_iframe
    assert "height:560px" in map_iframe

    assert getattr(by_id["citation-selector-dd"], "visible", True) is False

    # Rail buttons keep plain text names (used as aria-label and tooltip), without raw glyphs
    nav_labels = {eid: getattr(by_id[eid], "value", "") for eid in ("nav-cmd", "nav-map", "nav-kb", "nav-ops")}
    assert nav_labels == {
        "nav-cmd": "Pusat Komando", "nav-map": "Peta & Rute", "nav-kb": "Basis Pengetahuan", "nav-ops": "Operasional & Log",
    }
    for eid, txt in nav_labels.items():
        for glyph in ("◈", "⌖", "◫", "▤"):
            assert glyph not in str(txt), f"Simbol raw {glyph} masih ada di {eid}: {txt}"

    # Ensure sidebar footer remains minimal without repeating topbar BMKG readout
    assert "BMKG:" not in snap_connected["sidebar_footer_html"]

    # Three home shortcuts plus all five scenarios reachable; operator-friendly labels without HITL jargon
    from src.ui.cards import QUICK_PROMPTS

    button_vals = [str(getattr(c, "value", "")) for c in demo.blocks.values() if type(c).__name__ == "Button"]
    first_lines = [v.split("\n", 1)[0] for v in button_vals]
    assert "Penugasan Armada" in first_lines
    assert "Penugasan HITL" not in first_lines
    for label, _ in QUICK_PROMPTS:
        assert first_lines.count(label) >= 1
    assert all(f"scn-{i}" in by_id for i in range(len(QUICK_PROMPTS)))
    assert all(f"quick-{i}" in by_id for i in range(3))

    # Inspector panels stay clean without nested card headings or filler stats
    cite_idle_clean = render_grounding_and_citations_html(None, [])
    trace_idle_clean = render_reasoning_trace_html([])
    assert "Audit Sumber" not in cite_idle_clean
    assert "10 Regulasi" not in cite_idle_clean
    assert "Thought · Action" not in trace_idle_clean
    assert "ink-card" not in cite_idle_clean
    assert "ink-card" not in trace_idle_clean

    acc_labels = {
        getattr(c, "elem_id", None): getattr(c, "label", "")
        for c in demo.blocks.values()
        if type(c).__name__ == "Accordion"
    }
    assert acc_labels.get("citation-accordion") == "Referensi dokumen"
    assert acc_labels.get("reasoning-trace-accordion") == "Jejak ReAct"
    assert acc_labels.get("mcp-accordion") == "Status alat MCP · 9"

    for passive_badge in ("25.497 Simpul", "Graf OSM Aktif", "GPS Peta", "Sinkronisasi DB", "Sinkronisasi SQLite"):
        assert passive_badge not in joined_html

    # Chatbot styled through scoped #cmd-chatbot with readable user/bot rows
    assert getattr(chatbots[0], "layout", None) == "bubble"
    assert ".user.message" in css or ".user-row" in css
    assert ".bot.message" in css or ".bot-row" in css

    # Dropdown & radio/checkbox choices never expose underscores as visible text
    for comp in demo.blocks.values():
        choices = getattr(comp, "choices", None)
        if choices:
            for item in choices:
                visible = item[0] if isinstance(item, tuple) else str(item)
                assert "_" not in visible, f"Pilihan UI masih mengandung underscore: {visible}"


def test_citation_links_and_agent_alerts_render_safely():
    from src.ui.components import link_citations, render_agent_alert_html, unlink_citations

    chunks = [
        {"source_file": "Perencanaan_TES_Tsunami.pdf", "page_number": 34, "text": "a"},
        {"source_file": "Perencanaan_TES_Tsunami.pdf", "page_number": 37, "text": "b"},
    ]
    raw = "Lokasi TES [Sumber: Perencanaan_TES_Tsunami.pdf, Hal. 37] wajib aman."
    linked = link_citations(raw, chunks, 1)
    assert 'href="#sumber-2"' in linked and "cite-ref" in linked
    assert "1 kutipan terverifikasi" in linked
    assert unlink_citations(linked) == raw

    for kind, needle in (
        ("missing_key", "GEMINI_API_KEY"),
        ("quota", "Kuota"),
        ("disconnected", "tidak terhubung"),
        ("error", "role=\"alert\""),
    ):
        assert needle in render_agent_alert_html(kind, "<detail>")
    assert "<detail>" not in render_agent_alert_html("error", "<detail>")


def test_motion_layer_fonts_fall_back_offline_and_respect_reduced_motion():
    from src.ui.cards import render_welcome_html
    from src.ui.motion import MOTION_CSS, MOTION_JS
    from src.ui.theme import CUSTOM_CSS, DISPLAY_STACK, HEAD_HTML

    # Plus Jakarta Sans first; Segoe UI Variable stays as the fallback, so offline nothing breaks.
    assert DISPLAY_STACK.startswith('"Plus Jakarta Sans"') and "Segoe UI Variable" in DISPLAY_STACK
    assert "display=swap" in HEAD_HTML and "fonts.googleapis" not in CUSTOM_CSS
    # Motion layer is wired in and switched off for people who ask for less motion.
    assert MOTION_CSS in CUSTOM_CSS and MOTION_JS in HEAD_HTML
    assert "prefers-reduced-motion: reduce" in MOTION_CSS and "prefers-reduced-motion: reduce" in MOTION_JS
    for name in ("pd-wave", "pd-spin", "pd-rise-far", "pd-halo", "pd-lift-out"):
        assert f"@keyframes {name}" in MOTION_CSS
    # The orb sits in a decorative wrapper that carries the halo and orbit ring.
    html = render_welcome_html("/orb.png")
    assert 'class="pd-orb-wrap" aria-hidden="true"' in html and 'alt=""' in html
    # The user bubble is capped on its row so short messages never wrap letter by letter.
    assert "#cmd-chatbot .user-row { max-width: min(78%, 640px) !important; }" in MOTION_CSS
    # The rail keeps overflow visible so tooltips are not clipped.
    assert "#pd-rail { overflow: visible !important; }" in MOTION_CSS


def test_liquid_glass_home_matches_reference_layout(tmp_path: Path):
    """Home per the reference: orb, one headline, glass composer, three capsules with tooltips."""
    from app import HOME_PLACEHOLDER, build_app
    from src.ui.backend_bridge import DashboardService
    from src.ui.cards import home_quick_tips, render_welcome_html
    from src.ui.liquid import LIQUID_CSS, LIQUID_JS
    from src.ui.theme import CUSTOM_CSS, HEAD_HTML

    home = render_welcome_html("/orb.png")
    assert "<h1>Apa yang bisa saya bantu?</h1>" in home
    for gone in ("Halo, Operator", "Telusuri pedoman", "<p>"):
        assert gone not in home
    # The orb keeps its asset (fallback and texture) and gains a WebGL canvas; no extra ring.
    assert 'class="orb"' in home and 'class="pd-orb-gl"' in home
    assert ".pd-welcome .pd-orb-wrap::after { content: none !important; display: none !important; }" in LIQUID_CSS
    assert HOME_PLACEHOLDER == "Tanyakan seputar evakuasi..."

    service = DashboardService(db_path=tmp_path / "liquid.db", api_key="", retriever=object())
    demo, _ = build_app(service=service)
    by_id = {getattr(c, "elem_id", None): c for c in demo.blocks.values() if getattr(c, "elem_id", None)}
    assert [by_id[f"quick-{i}"].value for i in range(3)] == ["Kriteria TES", "Rute terblokir", "Tugaskan armada"]
    tips = home_quick_tips()
    assert all(tips[f"quick-{i}"] for i in range(3)) and tips["quick-0"] in LIQUID_JS
    # Tools menu: the four items from the brief, all wired to their dialogs or panels.
    assert [by_id[i].value for i in ("btn-scenarios", "btn-agent-settings", "btn-toggle-inspector", "btn-reasoning-settings")] == [
        "Semua skenario", "Kendali agen", "Inspektor AI", "Pengaturan penalaran",
    ]
    assert by_id["btn-rail-settings"].value == "Pengaturan"
    # Layer is loaded last, so it is the final word on the shell.
    assert CUSTOM_CSS.endswith(LIQUID_CSS) and LIQUID_JS in HEAD_HTML
    # Background palette and slow ambient motion (20-35 s cycles), transform/opacity only.
    for colour in ("#070b16", "#0a1424", "#15c8ff", "#65e4ff", "#12548b", "#087d80", "#433b86", "#f5f7fa", "#94a3b8"):
        assert colour in LIQUID_CSS
    assert "pd-aurora-drift 32s" in LIQUID_CSS and "pd-aurora-breathe 26s" in LIQUID_CSS
    # Orb: WebGL with a CSS fallback, rendering paused when hidden, reduced motion respected.
    for needle in ("getContext('webgl'", "no-gl", "requestAnimationFrame", "document.hidden", "IntersectionObserver",
                   "WEBGL_lose_context", "prefers-reduced-motion: reduce"):
        assert needle in LIQUID_JS
    assert "prefers-reduced-motion: reduce" in LIQUID_CSS and "transition: all" not in LIQUID_CSS.lower()
    # Agent states drive the orb and the assistant avatar.
    for state in ('data-agent="thinking"', 'data-agent="streaming"', "pd-agent-done", 'data-agent="error"'):
        assert state in LIQUID_CSS
