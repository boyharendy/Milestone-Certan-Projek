"""Streamlit interactive decision-support dashboard for BPBD Kota Banda Aceh."""

from __future__ import annotations

import asyncio
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
from typing import Any, Coroutine, Dict, List, Optional

import streamlit as st
from streamlit_folium import st_folium

from src.agent_core import run_agent_query
from src.bmkg_service import fetch_latest_bmkg_earthquake
from src.bpbd_db import BPBDDatabase, BPBDDatabaseError
from src.data_loader import DANGER_POINTS, SHELTERS
from src.map_builder import build_evacuation_map
from src.osm_router import compute_ga_routes_for_map, get_cached_banda_aceh_graph, route_from_coordinates

ROOT = Path(__file__).resolve().parent
OUTPUT_DIR = ROOT / "output"

st.set_page_config(
    page_title="BPBD Banda Aceh — Tsunami Decision-Support Copilot",
    page_icon="🌊",
    layout="wide",
)


def _run_async(coro: Coroutine[Any, Any, Any]) -> Any:
    with ThreadPoolExecutor(max_workers=1) as pool:
        return pool.submit(asyncio.run, coro).result()


@st.cache_resource
def _load_graph():
    return get_cached_banda_aceh_graph()


def _init_state() -> None:
    if "origin_lat" not in st.session_state:
        st.session_state.origin_lat = DANGER_POINTS[0].lat
    if "origin_lon" not in st.session_state:
        st.session_state.origin_lon = DANGER_POINTS[0].lon
    if "bmkg_data" not in st.session_state:
        st.session_state.bmkg_data = fetch_latest_bmkg_earthquake()
    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []
    if "ga_result" not in st.session_state:
        st.session_state.ga_result = None


def _render_sidebar(db: BPBDDatabase) -> List[Dict[str, Any]]:
    st.sidebar.title("Pusdalops PB BPBD Banda Aceh")
    st.sidebar.caption("Sistem Agen Cerdas Mitigasi & Evakuasi Tsunami")

    st.sidebar.subheader("Feed Gempa Live BMKG")
    if st.sidebar.button("Refresh Gempa BMKG", use_container_width=True):
        st.session_state.bmkg_data = fetch_latest_bmkg_earthquake()
    bmkg = st.session_state.bmkg_data
    alert = bmkg.get("aceh_alert_level", "TIDAK_TERHUBUNG")
    if alert == "SIAGA_TSUNAMI":
        st.sidebar.error(f"Status Aceh: {alert}")
    elif alert == "WASPADA":
        st.sidebar.warning(f"Status Aceh: {alert}")
    elif alert == "AMAN":
        st.sidebar.success(f"Status Aceh: {alert}")
    else:
        st.sidebar.info(f"Status BMKG: {alert}")

    if bmkg.get("ok"):
        st.sidebar.write(
            f"**M {bmkg['magnitude']}** | {bmkg['kedalaman']} | "
            f"{bmkg['distance_to_banda_aceh_km']} km dari Banda Aceh\n\n"
            f"{bmkg['tanggal']} {bmkg['jam']}\n\n"
            f"_{bmkg['wilayah']}_\n\nPotensi: {bmkg['potensi']}"
        )
    else:
        st.sidebar.caption(bmkg.get("error_message", "Mode offline BMKG"))

    st.sidebar.divider()
    shelters = db.list_shelters()
    ready_fleet = db.list_fleet(status="READY")
    total_rem = sum(int(s["remaining_capacity"]) for s in shelters)
    st.sidebar.subheader("Ringkasan Operasional (SQLite)")
    st.sidebar.metric("Sisa Kapasitas 6 Shelter", f"{total_rem:,} jiwa")
    st.sidebar.metric("Armada READY", f"{len(ready_fleet)} unit ({sum(u['capacity'] for u in ready_fleet):,} jiwa)")

    if st.sidebar.button("Reset Simulasi DB", use_container_width=True):
        db.initialize(reset=True)
        st.session_state.ga_result = None
        st.rerun()
    return shelters


def _render_tab_map(shelters: List[Dict[str, Any]], graph: Any) -> None:
    st.subheader("Peta Jalan Raya Asli Banda Aceh & Rute Evakuasi Real-Time (OSM)")
    col_ctrl, col_map = st.columns([1, 2])

    with col_ctrl:
        preset_options = ["(Klik Peta / Custom GPS)"] + [f"{d.id} — {d.name}" for d in DANGER_POINTS]
        chosen_preset = st.selectbox("Pilih Titik Bahaya Preset", preset_options, index=1)
        if chosen_preset != "(Klik Peta / Custom GPS)":
            pid = chosen_preset.split(" — ", 1)[0]
            loc = next(d for d in DANGER_POINTS if d.id == pid)
            if st.button("Terapkan Titik Preset", use_container_width=True):
                st.session_state.origin_lat = loc.lat
                st.session_state.origin_lon = loc.lon

        origin_lat = st.number_input("Latitude Asal", value=float(st.session_state.origin_lat), format="%.5f")
        origin_lon = st.number_input("Longitude Asal", value=float(st.session_state.origin_lon), format="%.5f")
        st.session_state.origin_lat, st.session_state.origin_lon = origin_lat, origin_lon

        shelter_opts = ["Otomatis Terdekat"] + [s["shelter_id"] for s in shelters]
        target_choice = st.selectbox("Shelter Tujuan", shelter_opts)
        target_id = None if target_choice == "Otomatis Terdekat" else target_choice
        congestion = st.slider("Faktor Kemacetan", 1.0, 3.0, 1.0, 0.25)

        use_block = st.checkbox("Simulasikan Blokade / Jalan Putus")
        blocked_zones = None
        if use_block:
            b_lat = st.number_input("Lat Blokade", value=5.55720, format="%.5f")
            b_lon = st.number_input("Lon Blokade", value=95.28950, format="%.5f")
            b_rad = st.slider("Radius Blokade (m)", 100, 1000, 250, 50)
            blocked_zones = [(b_lat, b_lon, float(b_rad))]

    route_res = route_from_coordinates(
        origin_lat=origin_lat,
        origin_lon=origin_lon,
        target_shelter_id=target_id,
        blocked_zones=blocked_zones,
        congestion_factor=congestion,
        graph=graph,
    )

    with col_map:
        fmap = build_evacuation_map(
            shelters=shelters,
            dangers=list(DANGER_POINTS),
            active_route=route_res if route_res.get("ok") else None,
            blocked_zones=blocked_zones,
            clicked_origin=(origin_lat, origin_lon),
        )
        map_out = st_folium(fmap, height=520, width=None, returned_objects=["last_clicked"], key="evac_map")
        if map_out and map_out.get("last_clicked"):
            clicked = map_out["last_clicked"]
            new_lat, new_lon = round(float(clicked["lat"]), 5), round(float(clicked["lng"]), 5)
            if (new_lat, new_lon) != (round(origin_lat, 5), round(origin_lon, 5)):
                st.session_state.origin_lat = new_lat
                st.session_state.origin_lon = new_lon
                st.rerun()

    if route_res.get("ok"):
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Shelter Terpilih", route_res["target_shelter"])
        m2.metric("Jarak Jalan Riil", f"{route_res['distance_km']:.2f} km")
        m3.metric("Estimasi Kendaraan", f"{route_res['drive_time_min']:.2f} mnt")
        m4.metric("Estimasi Jalan Kaki", f"{route_res['walk_time_min']:.1f} mnt")
        if route_res.get("street_names"):
            st.info("**Ruas Jalan Dilalui:** " + " → ".join(route_res["street_names"]))
        shelter_map = {s["shelter_id"]: s["remaining_capacity"] for s in shelters}
        alt_rows = [
            {
                "Shelter": a["shelter_id"],
                "Jarak (km)": a["distance_km"],
                "Mobil (mnt)": a["drive_time_min"],
                "Jalan Kaki (mnt)": a["walk_time_min"],
                "Sisa Kapasitas Live": shelter_map.get(a["shelter_id"], a["capacity"]),
            }
            for a in route_res.get("alternatives", [])
        ]
        st.dataframe(alt_rows, use_container_width=True, hide_index=True)
    else:
        st.error(route_res.get("message", "Tidak ditemukan rute terbuka."))


def _render_tab_ga(db: BPBDDatabase, shelters: List[Dict[str, Any]], graph: Any) -> None:
    st.subheader("Optimasi Alokasi Armada (Genetic Algorithm) & Dispatch Operasional")
    c1, c2 = st.columns([1, 2])
    with c1:
        n_trucks = st.slider("Jumlah Truk GA", 1, 15, 5)
        cap_truck = st.slider("Kapasitas per Truk (jiwa)", 200, 1200, 600, 50)
        if st.button("Jalankan Optimasi GA", type="primary", use_container_width=True):
            st.session_state.ga_result = compute_ga_routes_for_map(n_trucks, cap_truck, graph=graph)
        if st.session_state.ga_result is None:
            st.session_state.ga_result = compute_ga_routes_for_map(5, 600, graph=graph)

        ga = st.session_state.ga_result
        if ga["is_feasible"]:
            st.success(f"FEASIBLE | Total Waktu: {ga['total_time_min']:.2f} mnt | Maks: {ga['max_time_min']:.2f} mnt")
        else:
            st.error(f"INFEASIBLE (Penalti={ga['total_penalty']:.1f}) — Tambah jumlah/kapasitas truk!")

        with st.form("dispatch_form"):
            st.markdown("**Catat Penugasan Evakuasi ke SQLite**")
            dz = st.selectbox("Titik Bahaya", [d.id for d in DANGER_POINTS])
            sh = st.selectbox("Shelter Tujuan", [s["shelter_id"] for s in shelters])
            ev_count = st.number_input("Jumlah Pengungsi", min_value=1, max_value=5000, value=350)
            ready_ids = [u["truck_id"] for u in db.list_fleet(status="READY")]
            sel_trucks = st.multiselect("Pilih Armada READY", ready_ids, default=ready_ids[:1])
            notes = st.text_input("Catatan Operasi", value="Evakuasi prioritas lapangan")
            if st.form_submit_button("Simpan Transaksi Dispatch", use_container_width=True):
                try:
                    receipt = db.create_dispatch(dz, sh, int(ev_count), sel_trucks, notes)
                    st.success(f"Tercatat ID #{receipt['dispatch_id']} — Sisa kapasitas {sh}: {receipt['shelter_remaining_capacity']:,}")
                    st.rerun()
                except BPBDDatabaseError as exc:
                    st.error(f"[{exc.code}] {exc.message} — {exc.suggestion}")

    with c2:
        ga_map = build_evacuation_map(
            shelters=shelters,
            dangers=list(DANGER_POINTS),
            ga_routes=st.session_state.ga_result.get("truck_routes") if st.session_state.ga_result else None,
        )
        st_folium(ga_map, height=460, width=None, returned_objects=[], key="ga_map")
        st.markdown("**Log Transaksi Penugasan Terbaru**")
        logs = db.list_dispatch_logs(limit=8)
        st.dataframe(logs if logs else [{"Info": "Belum ada transaksi dispatch tercatat."}], use_container_width=True, hide_index=True)


def _render_tab_agent() -> None:
    st.subheader("Asisten Agen Cerdas BPBD (ReAct + FastMCP + ChromaDB RAG)")
    demos = {
        "Kriteria TES Tsunami": "Berdasarkan pedoman resmi di korpus, jelaskan kriteria teknis lokasi dan kapasitas TES tsunami beserta sitasi dokumennya.",
        "Briefing Darurat Lengkap": "Cek armada READY, cek sisa kapasitas seluruh 6 shelter, optimasi GA 5 truk kapasitas 600, dan rangkum SOP peringatan dini Pusdalops PB.",
        "Cek Gempa BMKG Terkini": "Cek informasi gempa terkini resmi dari BMKG dan jelaskan status kesiapsiagaan untuk Kota Banda Aceh.",
        "Uji Self-Correction Rute": "Uji hitung_rute_evakuasi dengan start_node='Ulee Leu' dan blocked_edges=['Ulee_Lheue-Lambung_Junction'] lalu koreksi otomatis bila ditolak.",
        "Uji Penolakan OOD": "Periksa di korpus dokumen apakah ada tarif tiket konser musik dan resep mie aceh kepiting; jawab hanya bila ditemukan di dokumen.",
    }
    cols = st.columns(len(demos))
    queued_prompt: Optional[str] = None
    for idx, (label, prompt) in enumerate(demos.items()):
        if cols[idx].button(label, use_container_width=True):
            queued_prompt = prompt

    user_prompt = st.chat_input("Tanyakan SOP kebencanaan, cek shelter/gempa, atau minta optimasi rute...")
    active_query = queued_prompt or user_prompt
    if active_query:
        with st.spinner("Agen ReAct sedang menalar dan memanggil alat FastMCP..."):
            try:
                res = _run_async(run_agent_query(active_query))
                st.session_state.chat_history.append(res.to_dict())
            except Exception as exc:
                st.error(f"Eksekusi agen gagal: {exc}")

    for item in reversed(st.session_state.chat_history):
        with st.chat_message("user"):
            st.write(item["query"])
        with st.chat_message("assistant"):
            st.caption(
                f"Model: `{item['model_used']}` | Steps: {item['total_steps']} | "
                f"Self-Corrections: {item['self_correction_count']} | Grounded: `{item['grounding']['is_grounded']}`"
            )
            st.markdown(item["final_answer"])
            with st.expander("Lihat Jejak Penalaran (Thought -> Action -> Observation)"):
                st.json(item["steps"])


def _render_tab_eval() -> None:
    st.subheader("Bukti Evaluasi & Tolok Ukur Ilmiah (Milestone 1–4)")
    c1, c2, c3 = st.columns(3)
    for col, title, path in (
        (c1, "Milestone 2: GA & Sensitivitas", OUTPUT_DIR / "benchmark_results.json"),
        (c2, "Milestone 3: IR Retrieval (20 Kueri)", OUTPUT_DIR / "retrieval_benchmark.json"),
        (c3, "Milestone 4: ReAct + MCP (6 Skenario)", OUTPUT_DIR / "agent_transcripts.json"),
    ):
        with col:
            st.markdown(f"**{title}**")
            if path.exists():
                st.json(json.loads(path.read_text(encoding="utf-8")).get("summary", {}) if path.name != "benchmark_results.json" else json.loads(path.read_text(encoding="utf-8")).get("scenarios", {}))
            else:
                st.info(f"{path.name} belum dibuat.")

    img_cols = st.columns(2)
    for idx, fname in enumerate(("peta_rute_riil.png", "benchmark_sensitivity.png", "retrieval_similarity.png", "retrieval_ablation.png")):
        fpath = OUTPUT_DIR / fname
        if fpath.exists():
            img_cols[idx % 2].image(str(fpath), caption=fname, use_container_width=True)


def main() -> None:
    _init_state()
    db = BPBDDatabase()
    db.ensure_initialized()
    graph = _load_graph()
    shelters = _render_sidebar(db)

    tab_map, tab_ga, tab_agent, tab_eval = st.tabs(
        [
            "🗺️ Peta Evakuasi Riil Banda Aceh",
            "🚚 Optimasi GA & Dispatch",
            "🤖 Asisten Agen ReAct + MCP",
            "📊 Evaluasi Ilmiah (M1–M4)",
        ]
    )
    with tab_map:
        _render_tab_map(shelters, graph)
    with tab_ga:
        _render_tab_ga(db, shelters, graph)
    with tab_agent:
        _render_tab_agent()
    with tab_eval:
        _render_tab_eval()


if __name__ == "__main__":
    main()
