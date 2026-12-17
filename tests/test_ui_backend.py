"""TDD tests for Milestone 5 ReAct streaming/HITL/multi-turn, UI renderers, and backend bridge."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Any, Dict, List

import pytest


class _MultiTurnFakeBrain:
    """Deterministic brain recording conversation_history and testing HITL & citations."""

    def __init__(self, scripted_decisions: List[Dict[str, Any]]):
        self.decisions = list(scripted_decisions)
        self.seen_conversations: List[Any] = []
        self.model_used = "gemini-2.5-flash"

    async def next_decision(
        self,
        user_query: str,
        tools: List[Dict[str, Any]],
        history: List[Dict[str, Any]],
        conversation_history: Any = None,
    ) -> Dict[str, Any]:
        self.seen_conversations.append(conversation_history)
        if not self.decisions:
            return {"thought": "Selesai", "action": "final_answer", "final_answer": "Selesai."}
        return self.decisions.pop(0)


class _FakeToolClient:
    """In-memory ToolClientProtocol stub tracking live MCP calls."""

    def __init__(self, tool_results: Dict[str, Dict[str, Any]] | None = None):
        self.tool_results = dict(tool_results or {})
        self.calls: List[tuple[str, Dict[str, Any]]] = []

    async def list_tools(self) -> List[Dict[str, Any]]:
        return [
            {"name": "cari_dokumen_sop", "description": "Cari SOP", "input_schema": {}},
            {"name": "cek_status_shelter", "description": "Cek shelter", "input_schema": {}},
            {"name": "cek_armada_evakuasi", "description": "Cek armada", "input_schema": {}},
            {"name": "hitung_rute_evakuasi", "description": "Rute A*", "input_schema": {}},
            {"name": "hitung_rute_osm_riil", "description": "Rute OSM", "input_schema": {}},
            {"name": "optimasi_alokasi_armada", "description": "GA", "input_schema": {}},
            {"name": "catat_penugasan_evakuasi", "description": "Catat DB", "input_schema": {}},
            {"name": "cek_log_penugasan", "description": "Cek log", "input_schema": {}},
            {"name": "cek_gempa_bmkg_live", "description": "BMKG", "input_schema": {}},
        ]

    async def call_tool(self, name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        self.calls.append((name, dict(arguments)))
        if name in self.tool_results:
            return self.tool_results[name]
        return {"ok": True, "data": {"tool": name, "args": arguments}}


def test_react_agent_supports_multi_turn_history_and_stream_events():
    from src.agent_core import ReActAgent

    events: List[Dict[str, Any]] = []
    brain = _MultiTurnFakeBrain(
        [
            {
                "thought": "Perlu memeriksa dokumen SOP kriteria TES.",
                "action": "cari_dokumen_sop",
                "action_input": {"query": "kriteria TES tsunami"},
            },
            {
                "thought": "Sudah mendapat fakta valid.",
                "action": "final_answer",
                "final_answer": "TES harus berada di lokasi aman [Sumber: TES.pdf, Hal. 12].",
            },
        ]
    )
    client = _FakeToolClient(
        {
            "cari_dokumen_sop": {
                "ok": True,
                "data": {
                    "status": "accepted",
                    "top_score": 0.84,
                    "results": [
                        {
                            "source_file": "TES.pdf",
                            "page_number": 12,
                            "doc_type": "Pedoman_Teknis",
                            "section_heading": "BAB II",
                            "similarity_score": 0.84,
                            "text": "Bangunan TES wajib tahan gempa dan di luar rendaman parah.",
                        }
                    ],
                },
            }
        }
    )
    prior_chat = [
        {"role": "user", "content": "Halo, fokus wilayah Ulee Lheue."},
        {"role": "assistant", "content": "Siap memantau sektor Ulee Lheue."},
    ]
    agent = ReActAgent(brain=brain, tool_client=client, max_steps=6)

    res = asyncio.run(
        agent.run(
            "Bagaimana syarat TES-nya?",
            chat_history=prior_chat,
            on_event=lambda ev: events.append(ev),
        )
    )

    assert res.status == "completed"
    assert res.grounding.is_grounded is True
    assert len(brain.seen_conversations[0]) == 2
    assert brain.seen_conversations[0][0]["content"] == "Halo, fokus wilayah Ulee Lheue."
    event_types = [ev["type"] for ev in events]
    assert "tool_start" in event_types
    assert "step_completed" in event_types
    assert "completed" in event_types


def test_react_agent_human_in_the_loop_pauses_and_resumes_write_action():
    from src.agent_core import ReActAgent

    brain = _MultiTurnFakeBrain(
        [
            {
                "thought": "Operator meminta pengiriman armada, saya ajukan penugasan.",
                "action": "catat_penugasan_evakuasi",
                "action_input": {
                    "danger_point": "Peunayong",
                    "shelter_id": "Museum_Tsunami",
                    "evacuee_count": 120,
                    "truck_ids": ["TRK-01"],
                },
            },
            {
                "thought": "Penugasan berhasil dicatat setelah disetujui operator.",
                "action": "final_answer",
                "final_answer": "Penugasan TRK-01 ke Museum_Tsunami untuk 120 pengungsi telah dicatat.",
            },
        ]
    )
    client = _FakeToolClient(
        {
            "catat_penugasan_evakuasi": {
                "ok": True,
                "data": {"dispatch_id": 1, "shelter_id": "Museum_Tsunami"},
            }
        }
    )
    agent = ReActAgent(brain=brain, tool_client=client, max_steps=6)

    paused = asyncio.run(
        agent.run(
            "Kirim TRK-01 ke Museum_Tsunami untuk 120 warga Peunayong",
            confirm_actions=("catat_penugasan_evakuasi",),
        )
    )

    assert paused.status == "awaiting_confirmation"
    assert paused.pending_confirmation is not None
    assert paused.pending_confirmation["action"] == "catat_penugasan_evakuasi"
    assert client.calls == []

    rejected = asyncio.run(agent.resume_confirmation(paused.pending_confirmation, approved=False))
    assert rejected.status == "completed"
    assert client.calls == []

    # Fresh pause then approve executes the MCP tool once
    brain2 = _MultiTurnFakeBrain(
        [
            {
                "thought": "Menugaskan armada.",
                "action": "catat_penugasan_evakuasi",
                "action_input": {
                    "danger_point": "Peunayong",
                    "shelter_id": "Museum_Tsunami",
                    "evacuee_count": 120,
                    "truck_ids": ["TRK-01"],
                },
            },
            {
                "thought": "Selesai.",
                "action": "final_answer",
                "final_answer": "Transaksi dispatch #1 berhasil.",
            },
        ]
    )
    agent2 = ReActAgent(brain=brain2, tool_client=client, max_steps=6)
    paused2 = asyncio.run(
        agent2.run("Kirim TRK-01", confirm_actions=("catat_penugasan_evakuasi",))
    )
    approved = asyncio.run(agent2.resume_confirmation(paused2.pending_confirmation, approved=True))
    assert approved.status == "completed"
    assert len(client.calls) == 1
    assert client.calls[0][0] == "catat_penugasan_evakuasi"
    assert "dispatch #1" in approved.final_answer


def test_ui_components_render_escaped_details_citations_and_mcp_status():
    from src.ui.components import (
        render_grounding_and_citations_html,
        render_mcp_tool_status_html,
        render_reasoning_trace_html,
    )

    mcp_html = render_mcp_tool_status_html(
        {"cari_dokumen_sop": "success", "cek_status_shelter": "running"},
        mcp_connected=True,
    )
    assert "cari_dokumen_sop" in mcp_html
    assert "cek_status_shelter" in mcp_html
    assert "cek_gempa_bmkg_live" in mcp_html

    trace_html = render_reasoning_trace_html(
        [
            {
                "step_number": 1,
                "thought": "Cek aturan <script>alert(1)</script>",
                "action": "cari_dokumen_sop",
                "action_input": {"query": "TES"},
                "observation": {"ok": True, "data": {"top_score": 0.81}},
                "ok": True,
                "self_correction": False,
                "latency_ms": 42.5,
            }
        ]
    )
    assert "<details" in trace_html
    assert "&lt;script&gt;" in trace_html
    assert "<script>" not in trace_html

    cite_html = render_grounding_and_citations_html(
        grounding={
            "is_grounded": True,
            "has_rag_accepted": True,
            "has_rag_rejected_only": False,
            "valid_citations": [{"source_file": "TES.pdf", "page_number": 12}],
            "invalid_citations": [],
            "issues": [],
        },
        rag_chunks=[
            {
                "source_file": "TES.pdf",
                "page_number": 12,
                "doc_type": "Pedoman_Teknis",
                "section_heading": "BAB II",
                "similarity_score": 0.82,
                "text": "Kriteria bangunan aman <img onerror=x>.",
            }
        ],
        selected_index=0,
    )
    assert "TES.pdf" in cite_html
    assert "Hal. 12" in cite_html
    assert "<img" not in cite_html


def test_spatial_map_svg_renders_banda_aceh_nodes_and_routes():
    from src.ui.spatial_map import render_banda_aceh_map_svg

    svg = render_banda_aceh_map_svg(
        highlight_path=["Ulee_Lheue", "Alue_Deah_Junction", "Escape_Building_Alue_Deah"],
        blocked_edges=["Ulee_Lheue-Lambung_Junction"],
    )
    assert "<svg" in svg
    assert "Ulee Lheue" in svg or "Ulee_Lheue" in svg
    assert "Museum Tsunami" in svg or "Museum_Tsunami" in svg
    assert "polyline" in svg or "path" in svg


def test_backend_bridge_stream_chat_handles_missing_api_key_gracefully(tmp_path: Path):
    from src.ui.backend_bridge import DashboardService

    db_path = tmp_path / "test_bpbd.db"
    service = DashboardService(db_path=db_path, api_key="", retriever=object())

    frames = []

    async def _collect():
        async for frame in service.stream_chat(
            user_message="Cek status shelter terbuka",
            chat_history=[],
            require_confirmation=True,
            max_steps=6,
            ood_threshold=0.50,
        ):
            frames.append(frame)

    asyncio.run(_collect())
    assert len(frames) >= 1
    last = frames[-1]
    assert last.chatbot_messages[-1]["role"] == "assistant"
    assert "GEMINI_API_KEY" in last.chatbot_messages[-1]["content"]
    assert "error" in last.mcp_status_html.lower() or "siaga" in last.mcp_status_html.lower()


def test_backend_bridge_routing_ga_rag_and_safe_reset(tmp_path: Path):
    from src.knowledge_base.retriever import QueryStatus, RetrievalResult, SearchMode
    from src.knowledge_base.vector_store import SearchResultItem
    from src.ui.backend_bridge import DashboardService

    class _StubRet:
        threshold = 0.50

        def retrieve(self, query, top_k=4, doc_type=None, mode=SearchMode.HYBRID, alpha=0.70):
            if "nasi goreng" in query.lower():
                return RetrievalResult(
                    query=query,
                    status=QueryStatus.REJECTED_OOD,
                    items=[],
                    top_score=0.22,
                    threshold=self.threshold,
                    mode=mode,
                    rejection_reason="Skor di bawah ambang batas domain.",
                )
            return RetrievalResult(
                query=query,
                status=QueryStatus.ACCEPTED,
                items=[
                    SearchResultItem(
                        chunk_id="c1",
                        text="Pusdalops PB memantau peringatan dini 24 jam.",
                        source_file="perka-15.pdf",
                        doc_title="Perka 15",
                        doc_type="Regulasi_Hukum",
                        page_number=8,
                        chunk_index=0,
                        similarity_score=0.81,
                        distance=0.19,
                        section_heading="BAB II",
                    )
                ],
                top_score=0.81,
                threshold=self.threshold,
                mode=mode,
            )

    db_path = tmp_path / "ops.db"
    service = DashboardService(db_path=db_path, retriever=_StubRet())

    astar_out = service.run_route_comparison("Ulee_Lheue", ["Ulee_Lheue-Lambung_Junction"])
    assert astar_out["ok"] is True
    assert astar_out["astar_cost"] == pytest.approx(astar_out["ucs_cost"])
    assert "<svg" in astar_out["map_svg"]

    ga_out = service.run_ga_optimization(num_trucks=5, truck_capacity=600, pop_size=12, generations=10)
    assert ga_out["ok"] is True
    assert ga_out["summary"]["is_feasible"] is True

    rag_ok = service.run_rag_search("tugas Pusdalops PB", "hybrid", "Semua", 0.50, 0.70, 3)
    assert rag_ok["status"] == "accepted"
    assert "perka-15.pdf" in rag_ok["html"]

    rag_ood = service.run_rag_search("resep nasi goreng", "hybrid", "Semua", 0.50, 0.70, 3)
    assert rag_ood["status"] == "rejected_out_of_domain"

    denied = service.reset_simulation_db(confirmed=False)
    assert denied["ok"] is False
    allowed = service.reset_simulation_db(confirmed=True)
    assert allowed["ok"] is True

    # Null / edge safety checks (zero unhandled exceptions on empty/None Gradio widget inputs)
    assert service.submit_manual_dispatch("Peunayong", "Museum_Tsunami", None, ["TRK-01"])["ok"] is False  # type: ignore[arg-type]
    assert service.add_blocked_zone_record("Uji", None, None, None)["ok"] is False  # type: ignore[arg-type]
    assert service.update_field_condition(danger_point="Ulee_Lheue", evacuee_estimate=None, shelter_id="Museum_Tsunami", shelter_status="OPEN")["ok"] is True
    assert service._ops.warmup_knowledge_base() is True


def test_ood_threshold_and_humanized_streaming_progress(tmp_path: Path):
    from src.mcp_server import handle_cari_dokumen_sop
    from src.react_loop import ReActAgent
    from src.ui.chat_service import AgentChatService

    class _ThresholdRetriever:
        threshold = 0.50
        seen_thresholds = []

        def retrieve(self, query: str, top_k: int = 4, doc_type=None):
            from src.knowledge_base.retriever import QueryStatus, RetrievalResult, SearchMode

            self.seen_thresholds.append(float(self.threshold))
            return RetrievalResult(query=query, status=QueryStatus.ACCEPTED, items=[], top_score=0.72, threshold=float(self.threshold), mode=SearchMode.HYBRID)

    stub_ret = _ThresholdRetriever()
    raw = json.loads(handle_cari_dokumen_sop(query="tes tsunami", threshold=0.62, retriever=stub_ret))
    assert raw["ok"] is True
    assert stub_ret.seen_thresholds == [0.62]
    assert stub_ret.threshold == 0.50

    grounded_long_answer = (
        "Tempat Evakuasi Sementara tsunami wajib tahan gempa dan berada di luar zona rendaman berat "
        "sesuai pedoman teknis penanggulangan bencana Kota Banda Aceh dan standar kelayakan operasional "
        "Pusdalops BPBD untuk menjamin keselamatan warga sekitar [Sumber: TES.pdf, Hal. 4]."
    )
    brain = _MultiTurnFakeBrain([{"thought": "Cari SOP", "action": "cari_dokumen_sop", "action_input": {"query": "TES tsunami"}}, {"thought": "Jawab lengkap dengan sitasi", "action": "final_answer", "final_answer": grounded_long_answer}])
    client = _FakeToolClient({"cari_dokumen_sop": {"ok": True, "data": {"status": "accepted", "results": [{"source_file": "TES.pdf", "page_number": 4, "similarity_score": 0.85, "text": "TES wajib aman gempa"}]}}})
    agent = ReActAgent(brain=brain, tool_client=client, max_steps=4, ood_threshold=0.61)
    svc = AgentChatService(db_path=tmp_path / "stream.db", api_key_fn=lambda: "")

    frames = []

    async def _run_stream():
        async for fr in svc._drive_agent_stream(
            base_history=[],
            user_message="Syarat TES?",
            agent=agent,
            coro_factory=lambda cb: agent.run("Syarat TES?", on_event=cb),
        ):
            frames.append(fr)

    asyncio.run(_run_stream())
    assert client.calls[0][1].get("threshold") == pytest.approx(0.61)
    assert any("Pencarian Dokumen & SOP" in (fr.chatbot_messages[-1].get("content", "") + fr.status_label) for fr in frames)
    assert all("Memproses alat `cari_dokumen_sop`" not in fr.chatbot_messages[-1].get("content", "") for fr in frames)
    assert sum(1 for fr in frames if "Mengalirkan" in fr.status_label or "Selesai" in fr.status_label) >= 4
