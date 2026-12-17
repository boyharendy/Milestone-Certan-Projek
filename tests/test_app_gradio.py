"""TDD tests for Milestone 5 Gradio app construction, callbacks, clean domain naming, and CSS palette."""

from __future__ import annotations

import asyncio
from pathlib import Path

from src.knowledge_base.retriever import QueryStatus, RetrievalResult, SearchMode
from src.knowledge_base.vector_store import SearchResultItem


class _AppStubRetriever:
    threshold = 0.50

    def retrieve(self, query, top_k=4, doc_type=None, mode=SearchMode.HYBRID, alpha=0.70):
        return RetrievalResult(
            query=query,
            status=QueryStatus.ACCEPTED,
            items=[
                SearchResultItem(
                    chunk_id="chunk-app-1",
                    text="Standar bangunan Tempat Evakuasi Sementara (TES) tahan gempa.",
                    source_file="Perencanaan TES.pdf",
                    doc_title="Perencanaan TES",
                    doc_type="Pedoman_Teknis",
                    page_number=21,
                    chunk_index=0,
                    similarity_score=0.83,
                    distance=0.17,
                    section_heading="BAB III",
                )
            ],
            top_score=0.83,
            threshold=self.threshold,
            mode=mode,
        )


def test_app_builds_gradio_blocks_with_required_components(tmp_path: Path):
    import gradio as gr
    from app import build_app
    from src.ui.backend_bridge import DashboardService

    service = DashboardService(db_path=tmp_path / "ui_test.db", api_key="", retriever=_AppStubRetriever())
    demo, launch_kwargs = build_app(service=service)

    assert isinstance(demo, gr.Blocks)
    assert "css" in launch_kwargs and "theme" in launch_kwargs
    # Guard Gradio 6 launch() theme equality comparison against built-in themes
    _ = launch_kwargs["theme"].to_dict() == gr.themes.Default().to_dict()
    for token in ("#0b0c12", "#111822", "#f3f7fc", "#9faec1", "#58d9ff", "#63e5c2", "#ffca7b"):
        assert token in launch_kwargs["css"].lower()

    component_types = {type(comp).__name__ for comp in demo.blocks.values()}
    assert "Chatbot" in component_types
    assert "Accordion" in component_types
    assert "Tabs" in component_types

    # User-requested clean domain naming: no 'Milestone 1..5' clutter in component labels
    visible_labels = []
    for comp in demo.blocks.values():
        label = getattr(comp, "label", None)
        if isinstance(label, str) and label:
            visible_labels.append(label)
        val = getattr(comp, "value", None)
        if isinstance(val, str) and len(val) < 120:
            visible_labels.append(val)

    for label in visible_labels:
        assert "milestone" not in label.lower(), f"Label UI tidak boleh menyebut Milestone: {label}"


def test_app_gradio_handlers_and_direct_routing_flow(tmp_path: Path):
    from src.ui.backend_bridge import DashboardService

    service = DashboardService(db_path=tmp_path / "ops_flow.db", api_key="", retriever=_AppStubRetriever())

    # 1. Operational snapshot & manual dispatch lifecycle
    snap_before = service.get_operational_snapshot(skip_bmkg_network=True)
    assert "Museum_Tsunami" in {s["shelter_id"] for s in snap_before["shelters"]}
    assert "TRK-01" in snap_before["ready_truck_ids"]

    ok_disp = service.submit_manual_dispatch("Peunayong", "Museum_Tsunami", 100, ["TRK-01"], "Uji operator")
    assert ok_disp["ok"] is True
    assert ok_disp["receipt"]["dispatch_id"] == 1

    snap_after = service.get_operational_snapshot(skip_bmkg_network=True)
    assert "TRK-01" not in snap_after["ready_truck_ids"]
    assert len(snap_after["log_rows"]) == 1

    # 2. OSM GPS route computation works on real cached Banda Aceh road graph
    osm_out = service.run_osm_gps_route(
        origin_preset="Ulee_Lheue",
        origin_lat=5.56080,
        origin_lon=95.28650,
        target_shelter_id="Otomatis Terdekat",
        congestion_factor=1.2,
        block_zone=False,
        blocked_lat=5.55700,
        blocked_lon=95.29100,
        blocked_radius_m=250.0,
    )
    assert osm_out["ok"] is True
    assert "<svg" in osm_out["map_svg"]
    assert len(osm_out["alternatives"]) >= 1

    # 3. Empty chat message validation never crashes stream_chat
    empty_frames = []

    async def _collect_empty():
        async for frame in service.stream_chat("   ", []):
            empty_frames.append(frame)

    asyncio.run(_collect_empty())
    assert len(empty_frames) == 1
    assert empty_frames[0].chatbot_messages == []


def test_gradio_streaming_multi_turn_and_hitl_real_mcp_stdio(tmp_path: Path, monkeypatch):
    """Verify real FastMCP stdio integration across multi-turn streaming & HITL approval."""
    import src.ui.chat_service as chat_mod
    from src.ui.backend_bridge import DashboardService

    seen_conversations = []
    decision_queue = [
        # Turn 1: check shelter status via REAL FastMCP stdio
        {"thought": "Cek shelter aktif.", "action": "cek_status_shelter", "action_input": {}},
        {
            "thought": "Sudah mendapat daftar shelter.",
            "action": "final_answer",
            "final_answer": "Terdapat 6 shelter terbuka termasuk Museum_Tsunami.",
        },
        # Turn 2 (multi-turn): propose SQLite write -> triggers HITL confirmation pause
        {
            "thought": "Mencatat pengiriman TRK-01 sesuai konteks shelter sebelumnya.",
            "action": "catat_penugasan_evakuasi",
            "action_input": {
                "danger_point": "Peunayong",
                "shelter_id": "Museum_Tsunami",
                "evacuee_count": 150,
                "truck_ids": ["TRK-01"],
                "notes": "Simulasi UI",
            },
        },
        # Post-approval synthesis
        {
            "thought": "Penugasan berhasil tersimpan.",
            "action": "final_answer",
            "final_answer": "Penugasan TRK-01 untuk 150 warga Peunayong ke Museum_Tsunami telah disimpan.",
        },
    ]

    class _ScriptedGeminiBrain:
        def __init__(self, api_key: str = "dummy"):
            self.model_used = "gemini-2.5-flash"

        async def next_decision(self, user_query, tools, history, conversation_history=None):
            seen_conversations.append(list(conversation_history or []))
            return decision_queue.pop(0)

    monkeypatch.setattr(chat_mod, "GeminiReActBrain", _ScriptedGeminiBrain)
    db_path = tmp_path / "hitl_stdio.db"
    service = DashboardService(db_path=db_path, api_key="test-key", retriever=_AppStubRetriever())

    async def _run_scenario():
        try:
            # Turn 1
            turn1_frames = []
            async for frame in service.stream_chat(
                "Cek status shelter terbuka",
                [],
                require_confirmation=True,
            ):
                turn1_frames.append(frame)

            last_t1 = turn1_frames[-1]
            assert "Museum_Tsunami" in last_t1.chatbot_messages[-1]["content"]
            assert "<details" in last_t1.reasoning_trace_html
            assert "cek_status_shelter" in last_t1.mcp_status_html
            assert last_t1.pending_confirmation is None

            # Turn 2 (multi-turn context passed from Turn 1)
            turn2_frames = []
            async for frame in service.stream_chat(
                "Tugaskan TRK-01 untuk 150 warga Peunayong ke sana",
                last_t1.chatbot_messages,
                require_confirmation=True,
            ):
                turn2_frames.append(frame)

            paused_t2 = turn2_frames[-1]
            assert paused_t2.pending_confirmation is not None
            assert paused_t2.pending_confirmation["action"] == "catat_penugasan_evakuasi"
            assert "Museum_Tsunami" in paused_t2.confirmation_html
            assert any(m.get("content", "").startswith("Cek status shelter") for m in seen_conversations[-1])

            # Confirm execution via HITL approval button
            resumed_frames = []
            async for frame in service.resolve_confirmation(
                paused_t2.pending_confirmation,
                approved=True,
                chat_history=paused_t2.chatbot_messages,
            ):
                resumed_frames.append(frame)

            final_frame = resumed_frames[-1]
            assert final_frame.pending_confirmation is None
            assert "disimpan" in final_frame.chatbot_messages[-1]["content"]
        finally:
            await service._mcp_manager.reset()

    asyncio.run(_run_scenario())
    logs = service.db.list_dispatch_logs()
    assert len(logs) == 1
    assert logs[0]["shelter_id"] == "Museum_Tsunami"
    assert logs[0]["truck_ids"] == ["TRK-01"]


def test_select_launch_port_falls_back_when_preferred_port_busy():
    import socket
    from app import select_launch_port

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as occupied:
        occupied.bind(("127.0.0.1", 0))
        busy_port = occupied.getsockname()[1]
        picked = select_launch_port("127.0.0.1", busy_port, allow_fallback=True, max_tries=10)
        assert picked != busy_port
        assert busy_port < picked < busy_port + 10
        strict = select_launch_port("127.0.0.1", busy_port, allow_fallback=False)
        assert strict == busy_port


def test_page_load_draws_header_for_page_open_after_loading(tmp_path: Path):
    """Switching pages while the first load is still starting MCP must not reset the breadcrumb.

    The slow load step may not write the header; a step chained after it reads the page that is
    open by then and draws the header for that page.
    """
    from app import build_app
    from src.ui.backend_bridge import DashboardService

    service = DashboardService(db_path=tmp_path / "header_race.db", api_key="", retriever=_AppStubRetriever())
    demo, _ = build_app(service=service)
    deps = list(demo.fns.values())
    header = next(b for b in demo.blocks.values() if getattr(b, "elem_id", None) == "pd-header")

    load_dep = next(d for d in deps if any(t[1] == "load" for t in d.targets))
    assert header not in load_dep.outputs
    assert load_dep.inputs == []

    load_idx = deps.index(load_dep)
    header_dep = next(d for d in deps if d.trigger_after == load_idx)
    assert header_dep.outputs == [header]
    assert type(header_dep.inputs[0]).__name__ == "State"

    service.get_operational_snapshot(refresh_bmkg=False, skip_bmkg_network=True)
    ops_html = header_dep.fn("ops")
    kb_html = header_dep.fn("kb")
    assert "Operasional &amp; Log" in ops_html or "Operasional & Log" in ops_html
    assert "Basis Pengetahuan" in kb_html
    assert "Pusat Komando" not in ops_html


def test_chatbot_trace_metadata_passes_gradio6_postprocess(tmp_path: Path):
    from app import build_app
    from src.ui.backend_bridge import DashboardService
    from src.ui.chat_service import AgentChatService

    service = DashboardService(db_path=tmp_path / "postproc.db", api_key="", retriever=object())
    demo, _ = build_app(service=service)
    chatbot = next(c for c in demo.blocks.values() if type(c).__name__ == "Chatbot")

    sample_steps = [
        {
            "step_number": 1,
            "thought": "Mencari dokumen kriteria TES.",
            "action": "cari_dokumen_sop",
            "action_input": {"query": "kriteria TES"},
            "observation": {"ok": True},
            "ok": True,
            "latency_ms": 12.0,
        }
    ]
    pending_msgs = AgentChatService.build_chatbot_with_trace(
        history_messages=[
            {
                "role": "user",
                "content": [{"text": "Halo sebelumnya", "type": "text"}],
                "metadata": None,
                "options": None,
            }
        ],
        user_message="Jelaskan kriteria TES",
        steps=sample_steps,
        assistant_text="Memproses Pencarian Dokumen & SOP...",
        thought_done=False,
        elapsed_ms=0.0,
    )
    # Must validate through Gradio 6 Chatbot.postprocess without ValidationError on metadata.duration
    processed_pending = chatbot.postprocess(pending_msgs)
    assert len(processed_pending.root) >= 3

    done_msgs = AgentChatService.build_chatbot_with_trace(
        history_messages=[],
        user_message="Jelaskan kriteria TES",
        steps=sample_steps,
        assistant_text="Kriteria TES terpenuhi.",
        thought_done=True,
        elapsed_ms=145.0,
    )
    processed_done = chatbot.postprocess(done_msgs)
    assert len(processed_done.root) == 3

