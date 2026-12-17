"""Workspace builder for Operasional & Log: blockades, manual dispatch, field updates, reset and logs."""

from __future__ import annotations

import html
from typing import Any, Dict

import gradio as gr

from src.ui.backend_bridge import DashboardService
from src.ui.icons import icon_svg
from src.ui.labels import (
    danger_dropdown_choices,
    fleet_status_choices,
    shelter_dropdown_choices,
    shelter_status_choices,
)


ROUTE_DISCLAIMER_HTML = (
    '<p class="pd-note">Rute dihitung dari graf jalan OSM dan data operasional simulasi BPBD. '
    "Hasil tidak menjamin jalur aman; verifikasi kondisi lapangan sebelum bergerak.</p>"
)


def render_view_head(title: str, subtitle: str = "") -> str:
    """Workspace title (34px) with its one-line subtitle."""
    sub = f'<p class="pd-sub">{html.escape(subtitle)}</p>' if subtitle else ""
    return f'<div class="pd-viewtitle"><h1 class="pd-title">{html.escape(title)}</h1>{sub}</div>'


def render_card_head(title: str, subtitle: str = "", badge_html: str = "", icon: str = "") -> str:
    """Panel header: optional icon, title, optional subtitle and right-hand badge."""
    ic = icon_svg(icon, 19) if icon else ""
    sub_html = f'<p class="pd-note">{html.escape(subtitle)}</p>' if subtitle else ""
    return (
        f'<div class="pd-card-head"><div><h2>{html.escape(title)}</h2>{sub_html}</div>'
        f'<span class="pd-card-ic">{badge_html}{ic}</span></div>'
    )


def build_operations_view(
    svc: DashboardService,
    initial_snap: Dict[str, Any],
    header_html: gr.HTML,
    sidebar_footer_html: gr.HTML,
) -> tuple[gr.HTML, gr.Dataframe, gr.CheckboxGroup, gr.HTML, gr.HTML]:
    """Build Operasional & Log: live stats, five tabs of forms/lists, and the operations map."""
    truck_ids = [u["truck_id"] for u in initial_snap["fleet"]]

    # No page title here: the header breadcrumb already names the page. Stats and refresh share one row.
    with gr.Row(elem_id="ops-top", equal_height=False):
        ops_stats_html = gr.HTML(value=initial_snap.get("stats_html", ""), elem_classes=["no-progress-curtain"])
        refresh_ops_btn = gr.Button(
            "Segarkan", variant="secondary", elem_id="btn-ops-refresh", scale=0, min_width=130,
        )

    with gr.Tabs(elem_classes=["pd-tabs"]):
        with gr.Tab("Blokade jalan"):
            with gr.Row(equal_height=False, elem_classes=["pd-ws-grid"]):
                with gr.Column(min_width=0, elem_classes=["pd-panel", "pd-ws-side"]):
                    gr.HTML(render_card_head("Tambah blokade", icon="shield"))
                    blk_label = gr.Textbox(value="Simpang Ulee Lheue Terputus", label="Nama lokasi blokade")
                    with gr.Row(elem_classes=["pd-two"]):
                        blk_lat = gr.Number(value=5.55420, label="Latitude", precision=5)
                        blk_lon = gr.Number(value=95.28600, label="Longitude", precision=5)
                    blk_rad = gr.Slider(50, 1500, value=300, step=50, label="Radius (m)")
                    blk_reason = gr.Textbox(placeholder="Misal: jembatan retak atau genangan banjir", label="Keterangan lapangan")
                    blk_add_btn = gr.Button("Aktifkan blokade", variant="primary", elem_id="btn-blk-add")
                    blk_feedback_md = gr.Markdown("", elem_classes=["pd-feedback"])
                    blk_select_dd = gr.Dropdown(choices=initial_snap["blockade_choices"], value=None, label="Blokade aktif untuk dibuka")
                    blk_rm_btn = gr.Button("Buka kembali ruas jalan", variant="secondary", elem_id="btn-blk-remove")
                with gr.Column(min_width=0, elem_classes=["pd-ws-main"]):
                    ops_overview_map = gr.HTML(value=initial_snap["overview_map_html"], elem_classes=["pd-map-frame"])
                    with gr.Column(elem_classes=["pd-panel"]):
                        gr.HTML(render_card_head("Daftar blokade aktif"))
                        blk_active_df = gr.Dataframe(
                            headers=["ID", "Lokasi", "Lat", "Lon", "Radius (m)", "Keterangan"],
                            value=initial_snap["blockade_rows"],
                            interactive=False,
                            show_label=False,
                            label="Daftar blokade jalan aktif",
                            elem_classes=["pd-table"],
                        )

        with gr.Tab("Penugasan"):
            with gr.Row(equal_height=False, elem_classes=["pd-ws-grid"]):
                with gr.Column(min_width=0, elem_classes=["pd-panel", "pd-ws-side"]):
                    gr.HTML(render_card_head("Penugasan manual", icon="truck"))
                    disp_danger = gr.Dropdown(choices=danger_dropdown_choices(), value="Peunayong", label="Titik asal")
                    disp_shelter = gr.Dropdown(choices=shelter_dropdown_choices(), value="Museum_Tsunami", label="Shelter tujuan")
                    disp_count = gr.Number(value=120, precision=0, label="Jumlah pengungsi (jiwa)")
                    disp_trucks = gr.CheckboxGroup(choices=initial_snap["ready_truck_ids"], value=[], label="Armada siap tugas")
                    disp_notes = gr.Textbox(placeholder="Catatan lapangan opsional", label="Catatan operasi")
                    disp_submit_btn = gr.Button("Simpan penugasan", variant="primary", elem_id="btn-dispatch-save")
                    disp_feedback_md = gr.Markdown("", elem_classes=["pd-feedback"])
                    gr.HTML('<p class="pd-note">Penugasan dicatat ke basis data operasional simulasi dan muncul di Log aktivitas.</p>')
                with gr.Column(min_width=0, elem_classes=["pd-panel", "pd-ws-main"]):
                    gr.HTML(render_card_head("Kapasitas shelter & armada", icon="building"))
                    ops_cards_html = gr.HTML(value=initial_snap["cards_html"], elem_classes=["no-progress-curtain"])

        with gr.Tab("Lapangan"):
            with gr.Row(equal_height=False, elem_classes=["pd-ws-grid"]):
                with gr.Column(min_width=0, elem_classes=["pd-panel", "pd-ws-side"]):
                    gr.HTML(render_card_head("Kondisi lapangan", icon="pulse"))
                    fld_danger = gr.Dropdown(choices=danger_dropdown_choices(), value="Ulee_Lheue", label="Zona bahaya")
                    fld_est = gr.Number(value=450, precision=0, label="Estimasi pengungsi terkini")
                    fld_shelter = gr.Dropdown(choices=shelter_dropdown_choices(), value="Escape_Building_Lambung", label="Shelter")
                    fld_sh_status = gr.Dropdown(choices=shelter_status_choices(), value="OPEN", label="Status shelter")
                    fld_truck = gr.Dropdown(choices=truck_ids, value=truck_ids[0] if truck_ids else "TRK-01", label="Unit armada")
                    fld_tr_status = gr.Dropdown(choices=fleet_status_choices(), value="READY", label="Status armada")
                    fld_save_btn = gr.Button("Perbarui kondisi lapangan", variant="primary", elem_id="btn-field-save")
                    fld_feedback_md = gr.Markdown("", elem_classes=["pd-feedback"])
                with gr.Column(min_width=0, elem_classes=["pd-panel", "pd-ws-main"]):
                    gr.HTML(render_card_head("Reset data simulasi", icon="refresh"))
                    gr.HTML(
                        '<p class="pd-note">Mengembalikan shelter, armada, blokade, dan log ke kondisi awal basis data '
                        "simulasi. Tindakan ini tidak dapat dibatalkan; centang konfirmasi terlebih dahulu.</p>"
                    )
                    reset_confirm_chk = gr.Checkbox(value=False, label="Saya yakin mengembalikan data ke kondisi awal")
                    reset_btn = gr.Button("Reset basis data simulasi", variant="stop", elem_id="btn-reset-db")
                    reset_feedback_md = gr.Markdown("", elem_classes=["pd-feedback"])

        with gr.Tab("Log aktivitas"):
            with gr.Column(elem_classes=["pd-panel"]):
                gr.HTML(render_card_head("Log transaksi evakuasi", "Entri terbaru dari basis data operasional simulasi."))
                ops_logs_df = gr.Dataframe(
                    headers=["ID", "Titik asal", "Shelter", "Pengungsi", "Armada", "Catatan", "Waktu UTC"],
                    value=initial_snap["log_rows"],
                    interactive=False,
                    show_label=False,
                    label="Log transaksi evakuasi terbaru",
                    elem_classes=["pd-table"],
                )

    def _ops_outputs(snap: Dict[str, Any]):
        return (
            snap["header_html"],
            snap["sidebar_footer_html"],
            snap["cards_html"],
            snap["overview_map_html"],
            snap["log_rows"],
            snap["blockade_rows"],
            gr.update(choices=snap["blockade_choices"], value=None),
            gr.update(choices=snap["ready_truck_ids"], value=[]),
            snap.get("stats_html", ""),
        )

    ops_sync_targets = [
        header_html, sidebar_footer_html, ops_cards_html, ops_overview_map,
        ops_logs_df, blk_active_df, blk_select_dd, disp_trucks, ops_stats_html,
    ]

    refresh_ops_btn.click(
        fn=lambda: _ops_outputs(svc.get_operational_snapshot(refresh_bmkg=True, section_title="Operasional & Log")),
        inputs=[],
        outputs=ops_sync_targets,
    )

    def _add_blockade(label, lat, lon, rad, reason):
        res = svc.add_blocked_zone_record(label, lat, lon, rad, reason)
        snap = svc.get_operational_snapshot(skip_bmkg_network=True, section_title="Operasional & Log")
        return (res["message"], *_ops_outputs(snap))

    blk_add_btn.click(fn=_add_blockade, inputs=[blk_label, blk_lat, blk_lon, blk_rad, blk_reason], outputs=[blk_feedback_md, *ops_sync_targets])

    def _remove_blockade(sel):
        res = svc.remove_blocked_zone_record(sel)
        snap = svc.get_operational_snapshot(skip_bmkg_network=True, section_title="Operasional & Log")
        return (res["message"], *_ops_outputs(snap))

    blk_rm_btn.click(fn=_remove_blockade, inputs=[blk_select_dd], outputs=[blk_feedback_md, *ops_sync_targets])

    def _manual_dispatch(danger_pt, shelter_id, count, trucks, notes):
        res = svc.submit_manual_dispatch(danger_pt, shelter_id, count, trucks, notes)
        snap = svc.get_operational_snapshot(skip_bmkg_network=True, section_title="Operasional & Log")
        return (res["message"], *_ops_outputs(snap))

    disp_submit_btn.click(
        fn=_manual_dispatch, inputs=[disp_danger, disp_shelter, disp_count, disp_trucks, disp_notes], outputs=[disp_feedback_md, *ops_sync_targets]
    )

    def _update_field(d_pt, d_est, sh_id, sh_st, tr_id, tr_st):
        res = svc.update_field_condition(
            danger_point=d_pt,
            evacuee_estimate=int(d_est) if d_est is not None else None,
            shelter_id=sh_id,
            shelter_status=sh_st,
            truck_id=tr_id,
            fleet_status=tr_st,
        )
        snap = svc.get_operational_snapshot(skip_bmkg_network=True, section_title="Operasional & Log")
        return (res["message"], *_ops_outputs(snap))

    fld_save_btn.click(
        fn=_update_field, inputs=[fld_danger, fld_est, fld_shelter, fld_sh_status, fld_truck, fld_tr_status], outputs=[fld_feedback_md, *ops_sync_targets]
    )

    def _reset_db(confirm_chk: bool):
        if not confirm_chk:
            return ("Centang konfirmasi terlebih dahulu. Data tidak diubah.", False, *(gr.skip() for _ in ops_sync_targets))
        res = svc.reset_simulation_db(True)
        snap = svc.get_operational_snapshot(skip_bmkg_network=True, section_title="Operasional & Log")
        return (res["message"], False, *_ops_outputs(snap))

    reset_btn.click(fn=_reset_db, inputs=[reset_confirm_chk], outputs=[reset_feedback_md, reset_confirm_chk, *ops_sync_targets])

    return ops_cards_html, ops_logs_df, disp_trucks, ops_overview_map, ops_stats_html
