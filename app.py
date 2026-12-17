"""Interactive Gradio 6 web dashboard for Pusdalops BPBD Kota Banda Aceh."""

from __future__ import annotations

import asyncio
import hashlib
import html as _html
import json
import os
import re
import socket
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import gradio as gr

from src.ui.backend_bridge import DashboardService
from src.ui.cards import (
    AVATAR_HTML,
    EMPTY_CHATBOT_PLACEHOLDER,
    HOME_QUICK_INDEXES,
    HOME_QUICK_LABELS,
    LOGO_HTML,
    NAV_PAGES,
    QUICK_PROMPTS,
    quick_prompt_button_text,
    render_welcome_html,
)
from src.ui.chat_service import finalize_cancelled_history
from src.ui.components import (
    render_grounding_and_citations_html,
    render_mcp_tool_status_html,
    render_reasoning_trace_html,
)
from src.ui.icons import icon_svg
from src.ui.tabs import build_knowledge_view, build_navigation_view, build_operations_view
from src.ui.theme import CUSTOM_CSS, HEAD_HTML, build_gradio_theme

_QUICK_PROMPTS = QUICK_PROMPTS
_NAV_PAGES = NAV_PAGES

# The decorative orb is the only static asset the app serves.
ORB_PATH = ROOT / "assets" / "orb.png"
gr.set_static_paths(paths=[ORB_PATH])
ORB_URL = "/gradio_api/file=" + quote(ORB_PATH.as_posix(), safe="/:")

IDLE_STATUS = "Asisten Pusdalops"
LOCKED_PLACEHOLDER = "Setujui atau tolak usulan penugasan terlebih dahulu."
FOLLOWUP_PLACEHOLDER = "Tulis pertanyaan lanjutan..."
HOME_PLACEHOLDER = "Tanyakan seputar evakuasi..."


def render_agent_status_html(label: str = "", state: str = "idle") -> str:
    """Render the live one-line agent activity strip shown at the top of the composer."""
    text = label or IDLE_STATUS
    cls = {
        "running": "is-running",
        "done": "is-done",
        "stopped": "is-stopped",
        "waiting": "is-waiting",
        "error": "is-error",
    }.get(state, "")
    return (
        f'<div class="agent-status-strip {cls}" role="status" aria-live="polite">'
        f'<span class="agent-status-dot" aria-hidden="true"></span>{icon_svg("sparkle", 17)}'
        f"<span>{_html.escape(text)}</span></div>"
    )


def _frame_state(status_label: str, pending: Any, error_kind: str = "") -> str:
    if pending is not None:
        return "waiting"
    if error_kind:
        return "error"
    if status_label.startswith(("Selesai", "Kendala", "GEMINI", "Masukkan", "Tidak ada", "Konfirmasi gagal")):
        return "done"
    return "running"


def toggle_sidebar_visibility(is_collapsed: bool) -> Tuple[bool, Any, Any]:
    """Kept for API compatibility: the 92px icon rail is always visible in the current design."""
    next_collapsed = not bool(is_collapsed)
    return next_collapsed, gr.update(visible=not next_collapsed), gr.update(visible=next_collapsed)


def toggle_inspector_visibility(is_open: Optional[bool]) -> Tuple[bool, Any]:
    """Flip the AI Inspector column between open and closed."""
    next_open = not bool(is_open)
    return next_open, gr.update(visible=next_open)


def _short_citation_choices(choices: List[str]) -> List[Tuple[str, str]]:
    """Chip labels like "[1] PDF hlm. 34" while keeping the full choice string as the value."""
    out = []
    for choice in choices or []:
        m = re.match(r"^\[(\d+)\].*?Hal\.\s*(\d+)", choice)
        label = f"[{m.group(1)}] PDF hlm. {m.group(2)}" if m else choice.split(" · ")[0]
        out.append((label, choice))
    return out


def _pending_key(pending: Any) -> str:
    return hashlib.sha256(json.dumps(pending, sort_keys=True, default=str).encode("utf-8")).hexdigest()


def build_app(service: Optional[DashboardService] = None) -> Tuple[gr.Blocks, Dict[str, Any]]:
    """Construct the Pusdalops dashboard: icon rail, centred home, chat + AI Inspector, three workspaces."""
    svc = service or DashboardService()
    initial_snap = svc.get_operational_snapshot(skip_bmkg_network=True, section_title="Pusat Komando")
    consumed_confirmations: set[str] = set()

    with gr.Blocks(title="BPBD Banda Aceh — Pusat Komando Evakuasi Tsunami", fill_width=True) as demo:
        pending_conf_state = gr.State(None)
        rag_chunks_state = gr.State([])
        grounding_state = gr.State({})
        active_page_state = gr.State("cmd")
        inspector_open_state = gr.State(None)  # None = never toggled, True/False = operator choice
        submitted_msg_state = gr.State("")

        # ---------------- Dialogs ----------------
        with gr.Column(visible=False, elem_id="modal-scenarios", elem_classes=["pd-modal"]) as scen_modal:
            with gr.Column(elem_classes=["pd-dialog"]):
                with gr.Row(elem_classes=["pd-dialog-head"]):
                    gr.HTML("<h2>Semua skenario</h2>")
                    scen_close_btn = gr.Button("Tutup dialog", elem_classes=["pd-dialog-close"])
                scen_buttons = [
                    gr.Button(quick_prompt_button_text(label), elem_id=f"scn-{i}", elem_classes=["pd-scenario"])
                    for i, (label, _) in enumerate(_QUICK_PROMPTS)
                ]

        with gr.Column(visible=False, elem_id="modal-agent", elem_classes=["pd-modal"]) as agent_modal:
            with gr.Column(elem_classes=["pd-dialog"]):
                with gr.Row(elem_classes=["pd-dialog-head"]):
                    gr.HTML("<h2>Pengaturan agen</h2>")
                    agent_close_btn = gr.Button("Tutup dialog", elem_classes=["pd-dialog-close"])
                gr.HTML('<h3 class="pd-dialog-sec">Kendali agen</h3>')
                require_hitl_chk = gr.Checkbox(
                    value=True, label="Minta persetujuan sebelum mencatat penugasan", elem_id="agent-hitl",
                )
                gr.HTML('<h3 class="pd-dialog-sec">Penalaran</h3>')
                max_steps_slider = gr.Slider(
                    2, 10, value=8, step=1, label="Batas langkah penalaran", elem_id="agent-max-steps",
                )
                ood_threshold_slider = gr.Slider(0.35, 0.65, value=0.50, step=0.05, label="Ambang kemiripan domain")
                gr.HTML(
                    '<p class="pd-note">Pengaturan ini berlaku untuk sesi peramban ini saja. Seluruh transaksi '
                    "memakai basis data operasional simulasi.</p>"
                )
                agent_save_btn = gr.Button("Simpan pengaturan", variant="primary", elem_id="btn-agent-save")

        with gr.Column(visible=False, elem_id="modal-help", elem_classes=["pd-modal"]) as help_modal:
            with gr.Column(elem_classes=["pd-dialog"]):
                with gr.Row(elem_classes=["pd-dialog-head"]):
                    gr.HTML("<h2>Bantuan</h2>")
                    help_close_btn = gr.Button("Tutup dialog", elem_classes=["pd-dialog-close"])
                gr.HTML(
                    """
                    <div class="pd-note" style="font-size:14px;line-height:1.6;display:flex;flex-direction:column;gap:10px;">
                      <p><b style="color:#fff">Pusat Komando</b> · tanya SOP, status shelter, rute, atau ajukan penugasan. Jawaban mengalir langsung dari LLM; buka <b style="color:#fff">Inspektor AI</b> untuk sumber, jejak ReAct, dan status 9 alat MCP.</p>
                      <p><b style="color:#fff">Peta &amp; Rute</b> · bandingkan UCS dan A*, cari alamat atau GPS, dan optimasi armada GA.</p>
                      <p><b style="color:#fff">Basis Pengetahuan</b> · telusuri dokumen kebencanaan dan baca kutipan aslinya.</p>
                      <p><b style="color:#fff">Operasional &amp; Log</b> · kelola blokade, penugasan manual, kondisi lapangan, dan log.</p>
                      <p>Pintasan: <b style="color:#fff">Enter</b> kirim, <b style="color:#fff">Shift+Enter</b> baris baru, <b style="color:#fff">Esc</b> tutup dialog. Data operasional berasal dari basis data simulasi; rute tidak dijamin aman tanpa verifikasi lapangan.</p>
                    </div>
                    """.strip()
                )
                gr.HTML('<h3 style="font-size:15px;margin-top:4px;">Status sistem</h3>')
                sidebar_footer_html = gr.HTML(
                    value=initial_snap["sidebar_footer_html"], elem_id="sidebar-footer-slot", elem_classes=["no-progress-curtain"],
                )


        with gr.Row(elem_id="pd-app", equal_height=False) as app_frame:
            # ---------------- 92px icon rail ----------------
            with gr.Column(elem_id="pd-rail", min_width=92, scale=0):
                gr.HTML(LOGO_HTML, elem_classes=["pd-logo-wrap"])
                nav_cmd_btn = gr.Button("Pusat Komando", elem_id="nav-cmd", elem_classes=["nav-item", "nav-active"])
                nav_map_btn = gr.Button("Peta & Rute", elem_id="nav-map", elem_classes=["nav-item"])
                nav_kb_btn = gr.Button("Basis Pengetahuan", elem_id="nav-kb", elem_classes=["nav-item"])
                nav_ops_btn = gr.Button("Operasional & Log", elem_id="nav-ops", elem_classes=["nav-item"])
                gr.HTML("", elem_classes=["pd-rail-gap"])
                rail_help_btn = gr.Button("Bantuan", elem_id="btn-rail-help")
                rail_settings_btn = gr.Button("Pengaturan", elem_id="btn-rail-settings")
                gr.HTML(AVATAR_HTML, elem_classes=["pd-avatar-wrap"])

            # ---------------- Main column ----------------
            with gr.Column(elem_id="pd-main", scale=1, min_width=0):
                header_html = gr.HTML(
                    value=initial_snap["header_html"], elem_id="pd-header", elem_classes=["no-progress-curtain"],
                )

                # VIEW 1: PUSAT KOMANDO
                with gr.Column(elem_id="view-cmd", elem_classes=["pd-view", "is-idle"]) as view_cmd:
                    welcome_html = gr.HTML(render_welcome_html(ORB_URL), elem_id="cmd-welcome")
                    with gr.Row(elem_id="cmd-conv-head", visible=False) as conv_head:
                        gr.HTML('<h1 class="pd-title">Percakapan</h1>')
                        new_chat_btn = gr.Button(
                            "Percakapan baru", elem_id="btn-new-chat", scale=0, min_width=0,
                        )

                    with gr.Row(equal_height=False, elem_id="cmd-workspace-row"):
                        with gr.Column(elem_id="cmd-left-col", min_width=0):
                            chatbot = gr.Chatbot(
                                value=[],
                                show_label=False,
                                height=460,
                                layout="bubble",
                                elem_id="cmd-chatbot",
                                placeholder=EMPTY_CHATBOT_PLACEHOLDER,
                                buttons=["copy"],
                                avatar_images=(None, str(ORB_PATH)),
                                visible=False,
                            )
                            with gr.Row(elem_id="agent-recovery-row", visible=False) as recovery_row:
                                reconnect_btn = gr.Button("Sambungkan kembali", variant="primary", elem_id="btn-reconnect")
                                open_kb_btn = gr.Button("Buka dokumen", variant="secondary", elem_id="btn-open-kb")
                            with gr.Column(elem_id="hitl-panel", visible=False) as hitl_panel:
                                hitl_preview_html = gr.HTML(value="")
                                with gr.Row(elem_id="hitl-actions"):
                                    approve_btn = gr.Button("Setujui penugasan", variant="primary", elem_id="approve-btn")
                                    reject_btn = gr.Button("Tolak", variant="stop", elem_id="reject-btn")

                            with gr.Column(elem_id="cmd-composer"):
                                with gr.Row(elem_id="composer-strip"):
                                    agent_status_html = gr.HTML(
                                        value=render_agent_status_html(),
                                        elem_id="agent-status-slot",
                                        elem_classes=["no-progress-curtain"],
                                    )
                                with gr.Column(elem_id="composer-ink"):
                                    chat_input = gr.Textbox(
                                        placeholder=HOME_PLACEHOLDER,
                                        show_label=False,
                                        lines=1,
                                        max_lines=6,
                                        elem_id="cmd-chat-input",
                                        container=False,
                                        max_length=2000,
                                        autofocus=False,
                                    )
                                    with gr.Row(elem_id="composer-actions"):
                                        # One dropdown groups the secondary tools; opening and closing it is
                                        # client-side (HEAD_HTML), the items keep their Gradio events.
                                        with gr.Column(elem_id="composer-menu-wrap", min_width=0, scale=0):
                                            gr.Button("Menu alat", elem_id="btn-composer-menu")
                                            with gr.Column(elem_id="composer-menu", min_width=0):
                                                scenarios_btn = gr.Button("Semua skenario", elem_id="btn-scenarios")
                                                agent_settings_btn = gr.Button("Kendali agen", elem_id="btn-agent-settings")
                                                inspector_toggle_btn = gr.Button(
                                                    "Inspektor AI", elem_id="btn-toggle-inspector", elem_classes=["pd-textbtn"],
                                                )
                                                reasoning_settings_btn = gr.Button(
                                                    "Pengaturan penalaran", elem_id="btn-reasoning-settings",
                                                )
                                        gr.HTML("", elem_classes=["pd-grow"])
                                        send_btn = gr.Button("Kirim", elem_id="cmd-send-btn")
                                        stop_btn = gr.Button("Hentikan", variant="stop", elem_id="cmd-stop-btn", visible=False)

                        with gr.Column(visible=False, elem_id="cmd-right-col", min_width=0) as cmd_right_col:
                            with gr.Row(elem_id="inspector-head"):
                                gr.HTML("<h2>Inspektor AI</h2>")
                                close_insp_btn = gr.Button("Tutup inspektor", elem_id="btn-close-inspector")
                            with gr.Accordion(
                                "Referensi dokumen", open=True, elem_id="citation-accordion", elem_classes=["pd-acc"],
                            ) as citation_acc:
                                citation_selector = gr.Radio(
                                    choices=[],
                                    value=None,
                                    show_label=False,
                                    label="Pilih sumber",
                                    visible=False,
                                    elem_id="citation-selector-dd",
                                    container=False,
                                    interactive=True,
                                )
                                citation_panel_html = gr.HTML(
                                    value=render_grounding_and_citations_html({}, []), elem_id="citation-panel",
                                )
                            with gr.Accordion(
                                "Jejak ReAct", open=True, elem_id="reasoning-trace-accordion", elem_classes=["pd-acc"],
                            ):
                                reasoning_html = gr.HTML(value=render_reasoning_trace_html([]))
                            with gr.Accordion(
                                "Status alat MCP · 9", open=True, elem_id="mcp-accordion", elem_classes=["pd-acc"],
                            ):
                                mcp_status_html = gr.HTML(
                                    value=render_mcp_tool_status_html(mcp_connected=False),
                                    elem_id="mcp-status-panel",
                                    elem_classes=["no-progress-curtain"],
                                )

                    with gr.Row(elem_id="cmd-quick-row") as quick_row:
                        quick_buttons = [
                            gr.Button(HOME_QUICK_LABELS[i], elem_id=f"quick-{n}")
                            for n, i in enumerate(HOME_QUICK_INDEXES)
                        ]
                    cite_jump_input = gr.Textbox(value="", visible="hidden", elem_id="cite-jump-input")
                    cite_jump_btn = gr.Button("Buka sumber", visible="hidden", elem_id="cite-jump-btn")

                with gr.Column(visible=False, elem_id="view-map", elem_classes=["pd-view"]) as view_map:
                    build_navigation_view(svc, initial_snap)

                with gr.Column(visible=False, elem_id="view-kb", elem_classes=["pd-view"]) as view_kb:
                    build_knowledge_view(svc)

                with gr.Column(visible=False, elem_id="view-ops", elem_classes=["pd-view"]) as view_ops:
                    ops_cards_html, ops_logs_df, disp_trucks, ops_overview_map, ops_stats_html = build_operations_view(
                        svc, initial_snap, header_html, sidebar_footer_html
                    )

        # ---------------- Navigation ----------------
        nav_buttons = [nav_cmd_btn, nav_map_btn, nav_kb_btn, nav_ops_btn]
        view_containers = [view_cmd, view_map, view_kb, view_ops]

        def _switch_page(target_key: str):
            page_title = dict((k, t) for k, t, _ in _NAV_PAGES).get(target_key, "Pusat Komando")
            snap = svc.get_operational_snapshot(
                skip_bmkg_network=True, mcp_connected=svc._mcp_manager.connected, section_title=page_title
            )
            vis_updates = [gr.update(visible=(k == target_key)) for k, _, _ in _NAV_PAGES]
            btn_updates = [
                gr.update(elem_classes=["nav-item", "nav-active"] if k == target_key else ["nav-item"])
                for k, _, _ in _NAV_PAGES
            ]
            return (*vis_updates, *btn_updates, snap["header_html"], target_key)

        nav_outputs = [*view_containers, *nav_buttons, header_html, active_page_state]
        for btn, (page_key, _, _) in zip(nav_buttons, _NAV_PAGES):
            btn.click(fn=lambda pk=page_key: _switch_page(pk), inputs=[], outputs=nav_outputs, show_progress="hidden")
        open_kb_btn.click(fn=lambda: _switch_page("kb"), inputs=[], outputs=nav_outputs, show_progress="hidden")

        # ---------------- Dialog toggles ----------------
        def _show():
            return gr.update(visible=True)

        def _hide():
            return gr.update(visible=False)

        for opener in (scenarios_btn,):
            opener.click(fn=_show, outputs=[scen_modal], show_progress="hidden", queue=False)
        for opener in (agent_settings_btn, reasoning_settings_btn, rail_settings_btn):
            opener.click(fn=_show, outputs=[agent_modal], show_progress="hidden", queue=False)
        rail_help_btn.click(fn=_show, outputs=[help_modal], show_progress="hidden", queue=False)
        scen_close_btn.click(fn=_hide, outputs=[scen_modal], show_progress="hidden", queue=False)
        agent_close_btn.click(fn=_hide, outputs=[agent_modal], show_progress="hidden", queue=False)
        help_close_btn.click(fn=_hide, outputs=[help_modal], show_progress="hidden", queue=False)
        agent_save_btn.click(
            fn=lambda req, steps, tau: (
                gr.update(visible=False),
                render_agent_status_html(
                    f"Pengaturan disimpan · persetujuan {'aktif' if req else 'nonaktif'}, {int(steps)} langkah, ambang {float(tau):.2f}",
                    "done",
                ),
            ),
            inputs=[require_hitl_chk, max_steps_slider, ood_threshold_slider],
            outputs=[agent_modal, agent_status_html],
            show_progress="hidden",
            queue=False,
        )

        # Shortcuts fill the composer; the operator can still edit before sending.
        for btn, idx in zip(quick_buttons, HOME_QUICK_INDEXES):
            btn.click(fn=lambda p=_QUICK_PROMPTS[idx][1]: p, inputs=[], outputs=[chat_input], show_progress="hidden", queue=False)
        for btn, (_, prompt_text) in zip(scen_buttons, _QUICK_PROMPTS):
            btn.click(
                fn=lambda p=prompt_text: (p, gr.update(visible=False)),
                inputs=[],
                outputs=[chat_input, scen_modal],
                show_progress="hidden",
                queue=False,
            )

        def _toggle_inspector(is_open):
            next_open, col_upd = toggle_inspector_visibility(is_open)
            return next_open, col_upd, gr.update(value="Tutup inspektor" if next_open else "Inspektor AI")

        inspector_toggle_btn.click(
            fn=_toggle_inspector,
            inputs=[inspector_open_state],
            outputs=[inspector_open_state, cmd_right_col, inspector_toggle_btn],
            show_progress="hidden",
            queue=False,
        )
        close_insp_btn.click(
            fn=lambda: (False, gr.update(visible=False), gr.update(value="Inspektor AI")),
            inputs=[],
            outputs=[inspector_open_state, cmd_right_col, inspector_toggle_btn],
            show_progress="hidden",
            queue=False,
        )

        # ---------------- Page load ----------------
        async def _on_page_load():
            mcp_ok = await svc.ensure_mcp_ready()
            asyncio.create_task(asyncio.to_thread(svc._ops.warmup_knowledge_base))
            snap = svc.get_operational_snapshot(refresh_bmkg=True, mcp_connected=mcp_ok)
            return (
                snap["sidebar_footer_html"],
                snap["cards_html"],
                snap["overview_map_html"],
                snap["log_rows"],
                gr.update(choices=snap["ready_truck_ids"]),
                render_mcp_tool_status_html(mcp_connected=mcp_ok),
                snap["stats_html"],
            )

        # The header names the open page. Starting MCP and refreshing BMKG can take seconds on the
        # first load, and the operator may switch pages meanwhile; reading the page when the load
        # starts put "Pusat Komando" back over the page they had opened. So the header is drawn
        # after the load, from the page that is open by then (BMKG comes from the fresh cache).
        def _header_for_open_page(curr_page: str):
            page_title = dict((k, t) for k, t, _ in _NAV_PAGES).get(curr_page or "cmd", "Pusat Komando")
            snap = svc.get_operational_snapshot(
                skip_bmkg_network=True, mcp_connected=svc._mcp_manager.connected, section_title=page_title
            )
            return snap["header_html"]

        demo.load(
            fn=_on_page_load,
            inputs=[],
            outputs=[
                sidebar_footer_html, ops_cards_html, ops_overview_map,
                ops_logs_df, disp_trucks, mcp_status_html, ops_stats_html,
            ],
            show_progress="hidden",
        ).then(
            fn=_header_for_open_page,
            inputs=[active_page_state],
            outputs=[header_html],
            show_progress="hidden",
        )

        # ---------------- Chat streaming ----------------
        def _frame_to_outputs(frame):
            choices = _short_citation_choices(frame.citation_choices)
            selected_val = choices[0][1] if choices else None
            show_hitl = frame.pending_confirmation is not None
            n_src = len(frame.citation_choices or [])
            return (
                render_agent_status_html(
                    frame.status_label, _frame_state(frame.status_label, frame.pending_confirmation, frame.error_kind)
                ),
                frame.chatbot_messages,
                frame.mcp_status_html,
                frame.reasoning_trace_html,
                frame.citation_panel_html,
                gr.update(choices=choices, value=selected_val, visible=bool(choices)),
                frame.rag_chunks,
                frame.grounding_dict,
                frame.pending_confirmation,
                frame.confirmation_html,
                gr.update(visible=show_hitl),
                gr.update(visible=frame.error_kind in {"disconnected", "quota", "error"}),
                gr.update(label=f"Referensi dokumen · {n_src}" if n_src else "Referensi dokumen"),
            )

        ops_refresh_targets = [
            header_html, sidebar_footer_html, ops_cards_html, ops_overview_map, ops_logs_df, disp_trucks, ops_stats_html,
        ]
        frame_targets = [
            agent_status_html, chatbot, mcp_status_html, reasoning_html, citation_panel_html,
            citation_selector, rag_chunks_state, grounding_state, pending_conf_state,
            hitl_preview_html, hitl_panel, recovery_row, citation_acc,
        ]
        chat_outputs = [chat_input, *frame_targets, *ops_refresh_targets]
        skips_ops = tuple(gr.skip() for _ in ops_refresh_targets)
        chat_inputs = [
            submitted_msg_state, chatbot, require_hitl_chk, max_steps_slider, ood_threshold_slider,
            rag_chunks_state, pending_conf_state,
        ]

        def _snap_outputs():
            snap = svc.get_operational_snapshot(
                skip_bmkg_network=True, mcp_connected=svc._mcp_manager.connected, section_title="Pusat Komando"
            )
            return (
                snap["header_html"], snap["sidebar_footer_html"], snap["cards_html"], snap["overview_map_html"],
                snap["log_rows"], gr.update(choices=snap["ready_truck_ids"], value=[]), snap["stats_html"],
            )

        async def _handle_chat_and_refresh(user_msg, history, req_hitl, max_steps, ood_tau, prior_chunks=None, pending=None):
            if pending is not None:
                # A proposal is still waiting for the operator: never start another agent run.
                yield (
                    str(user_msg or ""),
                    render_agent_status_html(LOCKED_PLACEHOLDER, "waiting"),
                    *(gr.skip() for _ in frame_targets[1:]),
                    *skips_ops,
                )
                return
            last_frame = None
            steps_val = int(max_steps) if max_steps is not None else 8
            tau_val = float(ood_tau) if ood_tau is not None else 0.50
            async for frame in svc.stream_chat(
                user_message=user_msg, chat_history=history, require_confirmation=bool(req_hitl),
                max_steps=steps_val, ood_threshold=tau_val, prior_rag_chunks=prior_chunks or [],
            ):
                last_frame = frame
                yield (gr.skip(), *_frame_to_outputs(frame), *skips_ops)

            if last_frame is not None:
                restore = last_frame.restore_input or gr.skip()
                yield (restore, *_frame_to_outputs(last_frame), *_snap_outputs())

        composer_outputs = [chat_input, send_btn, stop_btn, approve_btn, reject_btn]

        def _lock_composer():
            return (
                gr.update(interactive=False),
                gr.update(visible=False),
                gr.update(visible=True),
                gr.update(interactive=False),
                gr.update(interactive=False),
            )

        def _unlock_composer(pending=None, history=None):
            if pending is not None:
                return (
                    gr.update(interactive=False, placeholder=LOCKED_PLACEHOLDER),
                    gr.update(visible=True, interactive=False),
                    gr.update(visible=False),
                    gr.update(interactive=True),
                    gr.update(interactive=True),
                )
            # An empty transcript (e.g. after "Percakapan baru" cancelled a run) is the start page again.
            return (
                gr.update(interactive=True, placeholder=FOLLOWUP_PLACEHOLDER if history else HOME_PLACEHOLDER),
                gr.update(visible=True, interactive=True),
                gr.update(visible=False),
                gr.update(interactive=True),
                gr.update(interactive=True),
            )

        active_layout_outputs = [
            welcome_html, quick_row, conv_head, chatbot, view_cmd, app_frame, cmd_right_col, inspector_open_state,
            inspector_toggle_btn,
        ]

        def _active_layout(inspector_state):
            # Open the inspector on send unless the operator closed it on purpose.
            open_insp = inspector_state is not False
            return (
                gr.update(visible=False),
                gr.update(visible=False),
                gr.update(visible=True),
                gr.update(visible=True),
                gr.update(elem_classes=["pd-view", "is-active"]),
                gr.update(elem_classes=["is-active"]),
                gr.update(visible=open_insp),
                open_insp,
                gr.update(value="Tutup inspektor" if open_insp else "Inspektor AI"),
            )

        def _capture_and_lock(msg: str, inspector_state, pending):
            text = str(msg or "")
            locked = _lock_composer()
            if pending is not None or not text.strip():
                # Nothing is sent: keep the typed text and the current layout; the handler explains why.
                return (text, gr.update(), *locked[1:], *(gr.skip() for _ in active_layout_outputs))
            return (text, gr.update(value="", interactive=False), *locked[1:], *_active_layout(inspector_state))

        agent_events = []
        for trigger in (send_btn.click, chat_input.submit):
            run_evt = trigger(
                fn=_capture_and_lock,
                inputs=[chat_input, inspector_open_state, pending_conf_state],
                outputs=[submitted_msg_state, *composer_outputs, *active_layout_outputs],
                show_progress="hidden",
                queue=False,
            ).then(fn=_handle_chat_and_refresh, inputs=chat_inputs, outputs=chat_outputs, show_progress="hidden")
            run_evt.then(
                fn=_unlock_composer, inputs=[pending_conf_state, chatbot], outputs=composer_outputs, show_progress="hidden", queue=False,
            )
            agent_events.append(run_evt)

        # ---------------- Human-in-the-Loop ----------------
        async def _handle_hitl_decision(approved: bool, pending, history, max_steps):
            if pending is not None:
                key = _pending_key(pending)
                if key in consumed_confirmations:
                    pending = None  # double click / replay: the decision was already applied once
                else:
                    consumed_confirmations.add(key)
            last_frame = None
            steps_val = int(max_steps) if max_steps is not None else 8
            async for frame in svc.resolve_confirmation(
                pending_confirmation=pending, approved=approved, chat_history=history, max_steps=steps_val,
            ):
                last_frame = frame
                yield (*_frame_to_outputs(frame), *skips_ops)

            if last_frame is not None:
                yield (*_frame_to_outputs(last_frame), *_snap_outputs())

        async def _approve(p, h, m):
            async for out in _handle_hitl_decision(True, p, h, m):
                yield out

        async def _reject(p, h, m):
            async for out in _handle_hitl_decision(False, p, h, m):
                yield out

        for btn, handler in ((approve_btn, _approve), (reject_btn, _reject)):
            hitl_evt = btn.click(
                fn=_lock_composer, inputs=[], outputs=composer_outputs, show_progress="hidden", queue=False,
            ).then(
                fn=handler,
                inputs=[pending_conf_state, chatbot, max_steps_slider],
                outputs=chat_outputs[1:],
                show_progress="hidden",
            )
            hitl_evt.then(
                fn=_unlock_composer, inputs=[pending_conf_state, chatbot], outputs=composer_outputs, show_progress="hidden", queue=False,
            )
            agent_events.append(hitl_evt)

        # ---------------- Stop, recovery ----------------
        def _stop_agent(history):
            history = finalize_cancelled_history(history)
            return (
                history,
                render_agent_status_html("Dihentikan oleh operator. Agen siap menerima perintah baru.", "stopped"),
                render_mcp_tool_status_html(mcp_connected=svc._mcp_manager.connected),
                None,
                "",
                gr.update(visible=False),
                *_unlock_composer(None, history),
            )

        stop_btn.click(
            fn=_stop_agent,
            inputs=[chatbot],
            outputs=[
                chatbot, agent_status_html, mcp_status_html, pending_conf_state,
                hitl_preview_html, hitl_panel, *composer_outputs,
            ],
            cancels=agent_events,
            show_progress="hidden",
            queue=False,
        )

        # New conversation: stop any running turn, clear the transcript and the inspector, back to the start page.
        def _new_conversation():
            return (
                [],  # chatbot
                "",  # submitted_msg_state
                None,  # pending_conf_state
                [],  # rag_chunks_state
                {},  # grounding_state
                render_agent_status_html(),
                render_mcp_tool_status_html(mcp_connected=svc._mcp_manager.connected),
                render_reasoning_trace_html([]),
                render_grounding_and_citations_html({}, []),
                gr.update(choices=[], value=None, visible=False),
                gr.update(label="Referensi dokumen"),
                "",
                gr.update(visible=False),  # hitl_panel
                gr.update(visible=False),  # recovery_row
                gr.update(value="", interactive=True, placeholder=HOME_PLACEHOLDER),
                gr.update(visible=True, interactive=True),  # send
                gr.update(visible=False),  # stop
                gr.update(interactive=True),
                gr.update(interactive=True),
                gr.update(visible=True),  # welcome
                gr.update(visible=True),  # quick row
                gr.update(visible=False),  # conv head
                gr.update(visible=False),  # chatbot
                gr.update(elem_classes=["pd-view", "is-idle"]),
                gr.update(elem_classes=[]),
                gr.update(visible=False),  # inspector
                None,  # inspector_open_state
                gr.update(value="Inspektor AI"),
            )

        new_chat_btn.click(
            fn=_new_conversation,
            inputs=[],
            outputs=[
                chatbot, submitted_msg_state, pending_conf_state, rag_chunks_state, grounding_state,
                agent_status_html, mcp_status_html, reasoning_html, citation_panel_html, citation_selector, citation_acc,
                hitl_preview_html, hitl_panel, recovery_row, *composer_outputs, *active_layout_outputs,
            ],
            cancels=agent_events,
            show_progress="hidden",
            queue=False,
        )

        async def _reconnect():
            ok = await svc.ensure_mcp_ready()
            snap = svc.get_operational_snapshot(skip_bmkg_network=True, mcp_connected=ok, section_title="Pusat Komando")
            label = "MCP terhubung kembali. Kirim ulang pertanyaan Anda." if ok else "MCP masih belum terhubung. Coba lagi sebentar lagi."
            return (
                snap["header_html"],
                render_mcp_tool_status_html(mcp_connected=ok),
                render_agent_status_html(label, "done" if ok else "error"),
                gr.update(visible=not ok),
            )

        reconnect_btn.click(
            fn=_reconnect,
            inputs=[],
            outputs=[header_html, mcp_status_html, agent_status_html, recovery_row],
            show_progress="hidden",
        )

        # ---------------- Citations ----------------
        def _select_citation(selected_choice: Optional[str], choices_chunks: List[Dict[str, Any]], g_dict: Dict[str, Any]):
            if not selected_choice or not choices_chunks:
                return render_grounding_and_citations_html(g_dict, choices_chunks, 0)
            idx = 0
            try:
                idx = max(0, int(str(selected_choice).split("]", 1)[0].lstrip("[")) - 1)
            except ValueError:
                idx = 0
            return render_grounding_and_citations_html(g_dict, choices_chunks, idx)

        citation_selector.change(
            fn=_select_citation,
            inputs=[citation_selector, rag_chunks_state, grounding_state],
            outputs=[citation_panel_html],
            show_progress="hidden",
        )

        def _jump_to_citation(payload: str, chunks: List[Dict[str, Any]], g_dict: Dict[str, Any]):
            from src.ui.mcp_manager import citation_choices

            try:
                n = int(str(payload or "").split("|", 1)[0])
            except ValueError:
                n = 1
            full = citation_choices(chunks or [])
            if not full:
                return gr.skip(), gr.skip(), True, gr.update(visible=True), gr.update(open=True), gr.update(value="Tutup inspektor")
            n = max(1, min(n, len(full)))
            return (
                gr.update(value=full[n - 1]),
                render_grounding_and_citations_html(g_dict, chunks, n - 1),
                True,
                gr.update(visible=True),
                gr.update(open=True),
                gr.update(value="Tutup inspektor"),
            )

        cite_jump_btn.click(
            fn=_jump_to_citation,
            inputs=[cite_jump_input, rag_chunks_state, grounding_state],
            outputs=[citation_selector, citation_panel_html, inspector_open_state, cmd_right_col, citation_acc, inspector_toggle_btn],
            show_progress="hidden",
        )

    return demo, {"theme": build_gradio_theme(), "css": CUSTOM_CSS, "head": HEAD_HTML}


def select_launch_port(host: str, preferred_port: int, allow_fallback: bool = True, max_tries: int = 20) -> int:
    """Return preferred_port when free, or pick the next open local port if occupied."""
    offsets = range(max_tries) if allow_fallback else (0,)
    for offset in offsets:
        cand = preferred_port + offset
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            try:
                sock.bind((host, cand))
                return cand
            except OSError:
                continue
    return preferred_port


def launch_app(server_name: Optional[str] = None, server_port: Optional[int] = None, inbrowser: bool = False) -> None:
    """Launch the interactive Gradio web dashboard locally.

    BPBD_DB_PATH (optional) points the dashboard and its MCP server at another SQLite file,
    e.g. a temporary copy for write tests.
    """
    db_override = os.getenv("BPBD_DB_PATH", "").strip()
    demo, launch_kwargs = build_app(DashboardService(db_path=db_override) if db_override else None)
    host = server_name or os.getenv("GRADIO_SERVER_NAME", "127.0.0.1")
    env_port = os.getenv("GRADIO_SERVER_PORT")
    preferred = int(server_port or env_port or "7860")
    port = select_launch_port(host, preferred, allow_fallback=(server_port is None and not env_port))
    if port != preferred:
        print(f"INFO: Port {preferred} sedang dipakai, beralih ke http://{host}:{port}")
    demo.queue(default_concurrency_limit=8).launch(
        server_name=host, server_port=port, inbrowser=inbrowser, show_error=False, footer_links=[], **launch_kwargs
    )


if __name__ == "__main__":
    launch_app()
