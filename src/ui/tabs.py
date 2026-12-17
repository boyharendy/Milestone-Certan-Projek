"""Workspace builders for Peta & Rute (UCS vs A*, address/GPS, GA fleet) and Basis Pengetahuan."""

from __future__ import annotations

from typing import Any, Dict

import gradio as gr

from src.ui.backend_bridge import DashboardService
from src.ui.geolocation import build_geolocation_js, handle_current_location_astar, handle_current_location_osm
from src.ui.components import rag_result_choices, render_rag_quote_html, render_rag_summary_html
from src.ui.labels import danger_dropdown_choices, doc_type_dropdown_choices, shelter_dropdown_choices
from src.ui.ops_tab import ROUTE_DISCLAIMER_HTML, build_operations_view, render_card_head
from src.ui.real_map import render_real_leaflet_map

__all__ = ["build_navigation_view", "build_knowledge_view", "build_operations_view"]


def build_navigation_view(svc: DashboardService, initial_snap: Dict[str, Any]) -> None:
    """Build Navigation & Fleet Corridor Optimization view focused on interactive controls."""
    base_map_html = render_real_leaflet_map(
        shelters=initial_snap["shelters"],
        hazard_demands=initial_snap["hazard_demands"],
        blocked_zones=initial_snap["blocked_zones"],
    )

    # The page title already sits in the header breadcrumb, so the view opens straight on its tools.
    with gr.Tabs(elem_classes=["pd-tabs"]):
        with gr.Tab("UCS vs A*"):
            with gr.Row(equal_height=False, elem_classes=["pd-ws-grid"]):
                with gr.Column(min_width=0, elem_classes=["pd-panel", "pd-ws-side"]):
                    gr.HTML(render_card_head("Parameter rute", icon="route"))
                    osm_astar_query = gr.Textbox(
                        value="Pelabuhan Ulee Lheue",
                        placeholder="Nama jalan, shelter, atau lat, lon",
                        label="Titik asal",
                    )
                    with gr.Row(elem_classes=["chip-row"]):
                        btn_preset_ulee = gr.Button("Ulee Lheue", size="sm", variant="secondary", elem_classes=["chip-btn"])
                        btn_preset_peunayong = gr.Button("Peunayong", size="sm", variant="secondary", elem_classes=["chip-btn"])
                        btn_preset_street = gr.Button("Iskandar Muda", size="sm", variant="secondary", elem_classes=["chip-btn"])
                    btn_geo_astar = gr.Button("Gunakan Lokasi Saat Ini", variant="secondary", elem_id="btn-geo-astar")
                    geo_payload_astar = gr.Textbox(value="", visible=False, elem_id="geo-payload-astar")
                    osm_astar_congestion = gr.Slider(1.0, 2.5, value=1.2, step=0.1, label="Faktor kepadatan arus")
                    run_real_astar_btn = gr.Button("Bandingkan rute", variant="primary", elem_id="btn-run-astar")
                    gr.HTML(ROUTE_DISCLAIMER_HTML)
                with gr.Column(min_width=0, elem_classes=["pd-ws-main"]):
                    real_astar_map = gr.HTML(value=base_map_html, elem_classes=["pd-map-frame"])
                    with gr.Column(elem_classes=["pd-panel"]):
                        real_astar_summary_md = gr.Markdown("Pilih titik asal lalu tekan **Bandingkan rute** untuk menghitung UCS dan A* pada graf jalan OSM.")
                        real_astar_df = gr.Dataframe(
                            headers=["Algoritma", "Total biaya", "Simpul diekspansi", "Waktu (ms)"],
                            value=[],
                            interactive=False,
                            show_label=False,
                            label="Perbandingan kinerja pencarian",
                        )

        with gr.Tab("Alamat & GPS"):
            with gr.Row(equal_height=False, elem_classes=["pd-ws-grid"]):
                with gr.Column(min_width=0, elem_classes=["pd-panel", "pd-ws-side"]):
                    gr.HTML(render_card_head("Parameter rute", icon="route"))
                    osm_free_query = gr.Textbox(
                        placeholder="Contoh: Masjid Raya Baiturrahman atau 5.554, 95.317",
                        label="Alamat atau koordinat",
                    )
                    osm_preset_dd = gr.Dropdown(
                        choices=[("Koordinat kustom / peta", "Koordinat Kustom"), *danger_dropdown_choices()],
                        value="Ulee_Lheue",
                        label="Titik pesisir",
                    )
                    btn_geo_osm = gr.Button("Gunakan Lokasi Saat Ini", variant="secondary", elem_id="btn-geo-osm")
                    geo_payload_osm = gr.Textbox(value="", visible=False, elem_id="geo-payload-osm")
                    with gr.Row(elem_classes=["pd-two"]):
                        osm_lat_num = gr.Number(value=5.56080, label="Latitude", precision=5)
                        osm_lon_num = gr.Number(value=95.28650, label="Longitude", precision=5)
                    osm_target_dd = gr.Dropdown(
                        choices=[("Otomatis terdekat", "Otomatis Terdekat"), *shelter_dropdown_choices()],
                        value="Otomatis Terdekat",
                        label="Shelter tujuan",
                    )
                    osm_congestion_slider = gr.Slider(1.0, 2.5, value=1.2, step=0.1, label="Faktor kepadatan arus")
                    osm_block_chk = gr.Checkbox(value=False, label="Tambah blokade uji sementara")
                    with gr.Row(elem_classes=["pd-two"]):
                        osm_blk_lat = gr.Number(value=5.55700, label="Lat blokade", precision=5)
                        osm_blk_lon = gr.Number(value=95.29100, label="Lon blokade", precision=5)
                    osm_blk_rad = gr.Slider(100, 600, value=250, step=50, label="Radius (m)")
                    run_osm_btn = gr.Button("Petakan rute", variant="primary", elem_id="btn-run-osm")
                    gr.HTML(ROUTE_DISCLAIMER_HTML)
                with gr.Column(min_width=0, elem_classes=["pd-ws-main"]):
                    osm_map_html = gr.HTML(value=base_map_html, elem_classes=["pd-map-frame"])
                    with gr.Column(elem_classes=["pd-panel"]):
                        osm_summary_md = gr.Markdown("Ketik alamat, pilih titik pesisir, atau gunakan GPS. Izin lokasi hanya diminta setelah Anda menekan tombol GPS.")
                        osm_alt_df = gr.Dataframe(
                            headers=["Shelter", "Jarak jalan (km)", "Berkendara (mnt)", "Jalan kaki (mnt)"],
                            value=[],
                            interactive=False,
                            show_label=False,
                            label="Alternatif shelter terdekat",
                        )

        with gr.Tab("Optimasi armada"):
            with gr.Row(equal_height=False, elem_classes=["pd-ws-grid"]):
                with gr.Column(min_width=0, elem_classes=["pd-panel", "pd-ws-side"]):
                    gr.HTML(render_card_head("Parameter genetik", icon="sliders"))
                    ga_sync_chk = gr.Checkbox(value=True, label="Sinkronkan data operasional (kapasitas, pengungsi, blokade)")
                    sync_fleet_btn = gr.Button("Muat armada siap tugas", variant="secondary", elem_id="btn-sync-fleet")
                    ga_trucks = gr.Slider(1, 15, value=5, step=1, label="Jumlah armada")
                    ga_cap = gr.Slider(200, 1000, value=600, step=50, label="Kapasitas per unit (jiwa)")
                    ga_pop = gr.Slider(20, 100, value=50, step=10, label="Ukuran populasi")
                    ga_gen = gr.Slider(20, 150, value=50, step=10, label="Jumlah generasi")
                    ga_mut = gr.Slider(0.05, 0.30, value=0.10, step=0.05, label="Laju mutasi")
                    run_ga_btn = gr.Button("Optimalkan alokasi", variant="primary", elem_id="btn-run-ga")
                    gr.HTML(ROUTE_DISCLAIMER_HTML)
                with gr.Column(min_width=0, elem_classes=["pd-ws-main"]):
                    ga_map_html = gr.HTML(value=base_map_html, elem_classes=["pd-map-frame"])
                    with gr.Column(elem_classes=["pd-panel"]):
                        ga_summary_md = gr.Markdown("Tekan **Optimalkan alokasi** untuk menjalankan Genetic Algorithm pada data operasional.")
                        ga_plan_df = gr.Dataframe(
                            headers=["Unit", "Zona", "Tujuan", "Jiwa", "Waktu (mnt)"],
                            value=[],
                            interactive=False,
                            show_label=False,
                            label="Rencana penugasan armada terbaik",
                        )
                        ga_plot = gr.Plot(show_label=False, label="Konvergensi GA")

    for btn, loc_val in (
        (btn_preset_ulee, "Pelabuhan Ulee Lheue"),
        (btn_preset_peunayong, "Kawasan Pasar Peunayong"),
        (btn_preset_street, "Sultan Iskandar Muda"),
    ):
        btn.click(fn=lambda v=loc_val: v, inputs=[], outputs=[osm_astar_query], show_progress="hidden")

    def _run_real_astar(q, cong):
        out = svc.run_real_osm_comparison(location_query=q, congestion_factor=cong)
        return out["map_html"], out["summary_md"], out["comparison_rows"]

    run_real_astar_btn.click(
        fn=_run_real_astar,
        inputs=[osm_astar_query, osm_astar_congestion],
        outputs=[real_astar_map, real_astar_summary_md, real_astar_df],
    )
    btn_geo_astar.click(
        fn=lambda payload, q, cong: handle_current_location_astar(svc, payload, q, cong),
        inputs=[geo_payload_astar, osm_astar_query, osm_astar_congestion],
        outputs=[osm_astar_query, real_astar_map, real_astar_summary_md, real_astar_df],
        js=build_geolocation_js(2),
    )

    def _sync_osm_preset(preset: str):
        from src.data_loader import DANGER_POINTS

        loc_map = {loc.id: (loc.lat, loc.lon) for loc in DANGER_POINTS}
        if preset in loc_map:
            return loc_map[preset][0], loc_map[preset][1]
        return gr.skip(), gr.skip()

    osm_preset_dd.change(fn=_sync_osm_preset, inputs=[osm_preset_dd], outputs=[osm_lat_num, osm_lon_num])

    def _run_osm_ui(free_addr, preset, lat, lon, target, congestion, blk_on, blk_lat, blk_lon, blk_rad):
        out = svc.run_osm_gps_route(
            preset, lat, lon, target, congestion, blk_on, blk_lat, blk_lon, blk_rad, free_address_query=free_addr
        )
        return out["map_html"], out["summary_md"], out["alternatives"], out.get("lat", lat), out.get("lon", lon)

    run_osm_btn.click(
        fn=_run_osm_ui,
        inputs=[
            osm_free_query, osm_preset_dd, osm_lat_num, osm_lon_num, osm_target_dd,
            osm_congestion_slider, osm_block_chk, osm_blk_lat, osm_blk_lon, osm_blk_rad,
        ],
        outputs=[osm_map_html, osm_summary_md, osm_alt_df, osm_lat_num, osm_lon_num],
    )
    btn_geo_osm.click(
        fn=lambda payload, target, cong, blk_on, blk_lat, blk_lon, blk_rad: handle_current_location_osm(
            svc, payload, target, cong, blk_on, blk_lat, blk_lon, blk_rad
        ),
        inputs=[
            geo_payload_osm, osm_target_dd, osm_congestion_slider,
            osm_block_chk, osm_blk_lat, osm_blk_lon, osm_blk_rad,
        ],
        outputs=[osm_free_query, osm_preset_dd, osm_lat_num, osm_lon_num, osm_map_html, osm_summary_md, osm_alt_df],
        js=build_geolocation_js(6),
    )

    def _sync_ready_trucks():
        ready = svc.db.list_fleet(status="READY")
        count = max(1, len(ready))
        avg_cap = int(sum(u["capacity"] for u in ready) / count) if ready else 600
        return count, avg_cap

    sync_fleet_btn.click(fn=_sync_ready_trucks, inputs=[], outputs=[ga_trucks, ga_cap])

    def _run_ga_ui(sync_db, trucks, cap, pop, gen, mut):
        out = svc.run_ga_optimization(trucks, cap, pop, gen, mut, sync_live_db=bool(sync_db))
        return out["map_html"], out["figure"], out["summary_md"], out["plan_rows"]

    run_ga_btn.click(
        fn=_run_ga_ui,
        inputs=[ga_sync_chk, ga_trucks, ga_cap, ga_pop, ga_gen, ga_mut],
        outputs=[ga_map_html, ga_plot, ga_summary_md, ga_plan_df],
    )


def build_knowledge_view(svc: DashboardService) -> None:
    """Build interactive Hybrid Knowledge Base search view with direct 1-click preset execution."""
    with gr.Row(elem_id="kb-searchbar"):
        rag_query_box = gr.Textbox(
            placeholder="Cari regulasi kebencanaan, Qanun Aceh, atau kriteria TES",
            show_label=False,
            label="Kueri penelusuran dokumen",
            container=False,
            lines=1,
        )
        rag_search_btn = gr.Button("Telusuri", variant="primary", elem_id="rag-search-btn", scale=0, min_width=120)
    with gr.Row(elem_classes=["chip-row"]):
        rag_ex_1 = gr.Button("Kriteria TES", size="sm", variant="secondary", elem_classes=["chip-btn"])
        rag_ex_2 = gr.Button("Peran Pusdalops PB", size="sm", variant="secondary", elem_classes=["chip-btn"])
        rag_ex_3 = gr.Button("Risiko bencana", size="sm", variant="secondary", elem_classes=["chip-btn"])
        rag_ex_4 = gr.Button("Uji luar domain", size="sm", variant="secondary", elem_classes=["chip-btn"])

    with gr.Column(elem_classes=["pd-panel", "pd-panel-tight"]):
        with gr.Row(elem_classes=["pd-filters"]):
            rag_doc_type = gr.Dropdown(choices=doc_type_dropdown_choices(), value="Semua", label="Kategori dokumen")
            rag_tau = gr.Slider(0.35, 0.65, value=0.50, step=0.05, label="Ambang luar domain")
            rag_alpha = gr.Slider(0.0, 1.0, value=0.70, step=0.05, label="Bobot semantik")
            rag_topk = gr.Slider(1, 8, value=4, step=1, label="Jumlah hasil")
        rag_mode = gr.Radio(
            choices=[("Hibrida (BM25 + vektor)", "hybrid"), ("Semantik vektor", "semantic"), ("Kata kunci BM25", "lexical")],
            value="hybrid",
            label="Metode pencarian",
        )

    rag_result_state = gr.State(None)
    with gr.Row(equal_height=False, elem_classes=["pd-ws-grid", "pd-kb-grid"]):
        with gr.Column(min_width=0, elem_classes=["pd-ws-main"]):
            rag_results_html = gr.HTML(value=render_rag_summary_html(None), elem_id="kb-summary")
            rag_picker = gr.Radio(
                choices=[], value=None, show_label=False, label="Hasil penelusuran", visible=False,
                elem_id="kb-result-picker", container=False,
            )
        with gr.Column(min_width=0, elem_classes=["pd-panel", "pd-ws-main"]):
            rag_quote_html = gr.HTML(value=render_rag_quote_html(None), elem_id="kb-quote")

    def _run_rag_ui(query, mode, doc_type, tau, alpha, topk):
        out = svc.run_rag_search(query, mode, doc_type, tau, alpha, topk)
        result = out.get("result")
        if result is None:
            msg = "Indeks dokumen belum siap atau terjadi kendala saat menelusuri. Coba lagi beberapa detik lagi."
            return render_rag_summary_html(None, msg), gr.update(choices=[], value=None, visible=False), render_rag_quote_html(None), None
        choices = rag_result_choices(result)
        return (
            render_rag_summary_html(result),
            gr.update(choices=choices, value=(0 if choices else None), visible=bool(choices)),
            render_rag_quote_html(result, 0),
            result,
        )

    rag_outputs = [rag_results_html, rag_picker, rag_quote_html, rag_result_state]
    rag_inputs = [rag_query_box, rag_mode, rag_doc_type, rag_tau, rag_alpha, rag_topk]
    rag_search_btn.click(fn=_run_rag_ui, inputs=rag_inputs, outputs=rag_outputs)
    rag_query_box.submit(fn=_run_rag_ui, inputs=rag_inputs, outputs=rag_outputs)
    rag_picker.change(
        fn=lambda sel, res: render_rag_quote_html(res, int(sel or 0)) if res is not None else gr.skip(),
        inputs=[rag_picker, rag_result_state],
        outputs=[rag_quote_html],
        show_progress="hidden",
    )
    for btn, ex_q in (
        (rag_ex_1, "kriteria teknis lokasi dan bangunan tempat evakuasi sementara tsunami"),
        (rag_ex_2, "peran dan tugas pengendalian operasi Pusdalops PB saat tanggap darurat"),
        (rag_ex_3, "pedoman pengkajian risiko bencana nasional indeks bahaya dan kerentanan"),
        (rag_ex_4, "prediksi nilai tukar dolar amerika dan jadwal liga inggris hari ini"),
    ):
        btn.click(
            fn=lambda mode, doc_type, tau, alpha, topk, q=ex_q: (q, *_run_rag_ui(q, mode, doc_type, tau, alpha, topk)),
            inputs=[rag_mode, rag_doc_type, rag_tau, rag_alpha, rag_topk],
            outputs=[rag_query_box, *rag_outputs],
        )
