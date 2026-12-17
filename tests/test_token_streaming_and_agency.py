"""Tests for real LLM token streaming, operator stop control, and visible MCP tool status (Milestone 5)."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Dict, List

import pytest

from tests.test_ui_backend import _FakeToolClient

_GROUNDED_ANSWER = (
    "TES wajib berada di atas elevasi rendaman tsunami dan mudah dijangkau warga "
    "dalam waktu evakuasi [Sumber: TES.pdf, Hal. 4]."
)
_SOP_RESULT = {
    "ok": True,
    "data": {
        "status": "accepted",
        "top_score": 0.85,
        "results": [
            {
                "source_file": "TES.pdf",
                "page_number": 4,
                "chunk_id": "tes-p4",
                "similarity_score": 0.85,
                "text": "TES wajib berada di atas elevasi rendaman tsunami.",
            }
        ],
    },
}


# ---------------------------------------------------------------------------
# 1. Partial JSON decoder used for token streaming
# ---------------------------------------------------------------------------


def test_extract_streaming_final_answer_waits_for_final_answer_action():
    from src.react_types import extract_streaming_final_answer

    assert extract_streaming_final_answer("") is None
    assert extract_streaming_final_answer('{"thought": "cari", "action": "cari_dokumen_sop"') is None
    # final_answer action declared but string not started yet
    assert extract_streaming_final_answer('{"thought": "x", "action": "final_answer", "action_input": {}') is None
    partial = '{"thought": "x", "action": "final_answer", "action_input": {}, "final_answer": "TES wajib ber'
    assert extract_streaming_final_answer(partial) == "TES wajib ber"


def test_extract_streaming_final_answer_decodes_escapes_and_holds_incomplete_sequences():
    from src.react_types import extract_streaming_final_answer

    head = '{"action": "final_answer", "final_answer": "'
    assert extract_streaming_final_answer(head + 'Baris 1\\nBaris \\"2\\"') == 'Baris 1\nBaris "2"'
    # incomplete escape and unicode escapes are held back instead of emitting garbage
    assert extract_streaming_final_answer(head + "Aman\\") == "Aman"
    assert extract_streaming_final_answer(head + "Suhu 30\\u00") == "Suhu 30"
    assert extract_streaming_final_answer(head + "Suhu 30\\u00b0C") == "Suhu 30°C"
    # surrogate pair (emoji) decoded as a single character
    assert extract_streaming_final_answer(head + "Siaga \\ud83d\\udea8") == "Siaga \U0001F6A8"
    # closing quote ends the string; trailing JSON ignored
    full = head + 'Selesai."}'
    assert extract_streaming_final_answer(full) == "Selesai."
    assert json.loads(full)["final_answer"] == "Selesai."


# ---------------------------------------------------------------------------
# 2. GeminiReActBrain streams real tokens and falls back safely
# ---------------------------------------------------------------------------


class _FakeModels:
    def __init__(self, chunks: List[str], fail_after: int | None = None, sync_text: str = ""):
        self.chunks = chunks
        self.fail_after = fail_after
        self.sync_text = sync_text
        self.stream_calls = 0
        self.sync_calls = 0

    def generate_content_stream(self, **_: Any):
        self.stream_calls += 1
        for i, piece in enumerate(self.chunks):
            if self.fail_after is not None and i >= self.fail_after:
                raise RuntimeError("503 UNAVAILABLE stream interrupted")
            yield SimpleNamespace(text=piece)

    def generate_content(self, **_: Any):
        self.sync_calls += 1
        return SimpleNamespace(text=self.sync_text)


def _brain_with(models: _FakeModels):
    from src.agent_core import GeminiReActBrain

    brain = GeminiReActBrain(api_key="test-key-not-real", model_name="gemini-test")
    brain.client = SimpleNamespace(models=models)
    return brain


def _decision_chunks(answer: str) -> List[str]:
    raw = json.dumps(
        {"thought": "Jawab", "action": "final_answer", "action_input": {}, "final_answer": answer},
        ensure_ascii=False,
    )
    return [raw[i : i + 7] for i in range(0, len(raw), 7)]


def test_gemini_brain_streams_final_answer_tokens_incrementally():
    models = _FakeModels(_decision_chunks(_GROUNDED_ANSWER))
    brain = _brain_with(models)
    deltas: List[str] = []

    async def _run():
        return await brain.next_decision("Syarat TES?", [], [], on_answer_delta=deltas.append)

    decision = asyncio.run(_run())
    assert decision["action"] == "final_answer"
    assert decision["final_answer"] == _GROUNDED_ANSWER
    assert models.stream_calls == 1 and models.sync_calls == 0
    assert len(deltas) >= 5, "jawaban harus dialirkan bertahap, bukan sekaligus"
    assert all(len(a) <= len(b) for a, b in zip(deltas, deltas[1:]))
    assert deltas[-1] == _GROUNDED_ANSWER


def test_gemini_brain_stream_failure_resets_draft_and_falls_back_to_sync():
    sync_json = json.dumps({"thought": "ok", "action": "final_answer", "final_answer": "Jawaban cadangan."})
    models = _FakeModels(_decision_chunks(_GROUNDED_ANSWER), fail_after=16, sync_text=sync_json)
    brain = _brain_with(models)
    deltas: List[str] = []

    async def _run():
        return await brain.next_decision("Syarat TES?", [], [], on_answer_delta=deltas.append)

    decision = asyncio.run(_run())
    assert decision["final_answer"] == "Jawaban cadangan."
    assert models.sync_calls == 1
    assert deltas and deltas[-1] == "", "draf parsial harus dibersihkan saat streaming gagal"


# ---------------------------------------------------------------------------
# 3. ReAct loop + chat service publish live token frames
# ---------------------------------------------------------------------------


class _StreamingFakeBrain:
    """Fake brain supporting on_answer_delta, mimicking GeminiReActBrain streaming."""

    model_used = "gemini-test-stream"

    def __init__(self, decisions: List[Dict[str, Any]]):
        self.decisions = list(decisions)

    async def next_decision(self, user_query, tools, history, conversation_history=None, on_answer_delta=None):
        decision = self.decisions.pop(0)
        if decision.get("action") == "final_answer" and on_answer_delta is not None:
            text = decision["final_answer"]
            for end in range(10, len(text) + 10, 10):
                on_answer_delta(text[:end])
                await asyncio.sleep(0.05)
        return decision


def _streaming_agent():
    from src.react_loop import ReActAgent

    brain = _StreamingFakeBrain(
        [
            {"thought": "Cari SOP", "action": "cari_dokumen_sop", "action_input": {"query": "TES"}},
            {"thought": "Jawab", "action": "final_answer", "final_answer": _GROUNDED_ANSWER},
        ]
    )
    client = _FakeToolClient({"cari_dokumen_sop": _SOP_RESULT})
    return ReActAgent(brain=brain, tool_client=client, max_steps=4)


def test_react_agent_emits_answer_delta_events_from_streaming_brain():
    agent = _streaming_agent()
    events: List[Dict[str, Any]] = []
    res = asyncio.run(agent.run("Syarat TES?", on_event=events.append))
    deltas = [ev["text"] for ev in events if ev["type"] == "answer_delta"]
    assert res.status == "completed"
    assert len(deltas) >= 5
    assert deltas[-1] == _GROUNDED_ANSWER


def test_chat_service_streams_live_tokens_then_publishes_verified_answer_once(tmp_path: Path):
    from src.ui.chat_service import STREAM_CURSOR, AgentChatService, message_text

    agent = _streaming_agent()
    svc = AgentChatService(db_path=tmp_path / "s.db", api_key_fn=lambda: "")
    frames = []

    async def _run():
        async for fr in svc._drive_agent_stream(
            base_history=[],
            user_message="Syarat TES?",
            agent=agent,
            coro_factory=lambda cb: agent.run("Syarat TES?", on_event=cb),
        ):
            frames.append(fr)

    asyncio.run(_run())
    live = [fr for fr in frames if fr.status_label.startswith("Mengalirkan token")]
    assert len(live) >= 3, "token LLM harus tampil bertahap selama generasi"
    live_texts = [message_text(fr.chatbot_messages[-1]) for fr in live]
    assert all(t.endswith(STREAM_CURSOR) for t in live_texts)
    assert len(live_texts[0]) < len(live_texts[-1])

    final = frames[-1]
    assert final.status_label == "Selesai · Terverifikasi"
    from src.ui.components import unlink_citations

    final_text = message_text(final.chatbot_messages[-1])
    # Display links each verified citation to its source panel; the underlying answer is unchanged.
    assert 'class="cite-ref"' in final_text and "kutipan terverifikasi" in final_text
    assert unlink_citations(final_text) == _GROUNDED_ANSWER
    # No simulated re-typing after real streaming
    assert not any(fr.status_label.startswith("Mengalirkan respons terverifikasi") for fr in frames)
    assert final.grounding_dict.get("is_grounded") is True
    assert final.citation_choices and "Relevansi" in final.citation_choices[0]
    assert "Selesai" in final.mcp_status_html and "ms" in final.mcp_status_html


def test_drive_agent_stream_cancels_agent_task_when_consumer_stops(tmp_path: Path):
    from src.ui.chat_service import AgentChatService

    svc = AgentChatService(db_path=tmp_path / "c.db", api_key_fn=lambda: "")
    agent = _streaming_agent()
    state: Dict[str, Any] = {}

    async def _slow_run(cb):
        state["task"] = asyncio.current_task()
        await cb({"type": "tool_start", "step_number": 1, "thought": "x", "action": "cari_dokumen_sop", "action_input": {}})
        await asyncio.sleep(30)

    async def _run():
        gen = svc._drive_agent_stream(base_history=[], user_message="q", agent=agent, coro_factory=_slow_run)
        first = await gen.__anext__()
        await gen.aclose()
        await asyncio.sleep(0)
        return first

    first = asyncio.run(_run())
    assert "Menjalankan alat" in first.status_label
    assert state["task"].cancelled() or state["task"].done()


# ---------------------------------------------------------------------------
# 4. Human agency: stop control + Gradio 6 list-content history handling
# ---------------------------------------------------------------------------


def test_finalize_cancelled_history_closes_pending_trace_and_drops_placeholders():
    from src.ui.chat_service import OPERATOR_STOP_NOTICE, finalize_cancelled_history, message_text

    gradio6_history = [
        {"role": "user", "metadata": None, "content": [{"type": "text", "text": "Tugaskan armada"}], "options": None},
        {
            "role": "assistant",
            "metadata": {"title": "Agen Sedang Menalar", "status": "pending", "duration": None},
            "content": [{"type": "text", "text": "• Langkah 1"}],
            "options": None,
        },
        {"role": "assistant", "metadata": None, "content": [{"type": "text", "text": "Memproses Cek Armada Evakuasi..."}], "options": None},
    ]
    out = finalize_cancelled_history(gradio6_history)
    assert [m["role"] for m in out] == ["user", "assistant", "assistant"]
    assert out[1]["metadata"]["status"] == "done"
    assert "duration" not in out[1]["metadata"]
    assert message_text(out[-1]) == OPERATOR_STOP_NOTICE

    streaming_history = [
        {"role": "user", "content": "Syarat TES?"},
        {"role": "assistant", "content": "TES wajib berada ▌"},
    ]
    out2 = finalize_cancelled_history(streaming_history)
    assert message_text(out2[1]) == "TES wajib berada"
    assert message_text(out2[-1]) == OPERATOR_STOP_NOTICE


def test_resolve_confirmation_strips_pending_messages_in_gradio6_format(tmp_path: Path):
    from src.ui.chat_service import AgentChatService

    svc = AgentChatService(db_path=tmp_path / "r.db", api_key_fn=lambda: "")
    history = [
        {"role": "user", "metadata": None, "content": [{"type": "text", "text": "Tugaskan TRK-01"}], "options": None},
        {"role": "assistant", "metadata": {"title": "Jejak", "status": "done"}, "content": [{"type": "text", "text": "• Langkah"}]},
        {
            "role": "assistant",
            "metadata": None,
            "content": [{"type": "text", "text": "Menunggu persetujuan operator sebelum menjalankan `catat_penugasan_evakuasi`"}],
        },
    ]

    async def _run():
        return [fr async for fr in svc.resolve_confirmation(None, True, history)]

    frames = asyncio.run(_run())
    assert len(frames[-1].chatbot_messages) == 1
    assert frames[-1].chatbot_messages[0]["role"] == "user"


def test_mcp_status_panel_shows_visible_state_and_latency_labels():
    from src.ui.cards import render_mcp_tool_status_html

    idle = render_mcp_tool_status_html()
    assert idle.count('class="tool-state-label"') == 9
    assert "Semua alat siaga" in idle

    live = render_mcp_tool_status_html(
        {"cari_dokumen_sop": "success", "cek_armada_evakuasi": "running", "catat_penugasan_evakuasi": "awaiting_confirmation"},
        tool_details={"cari_dokumen_sop": "753 ms", "cek_armada_evakuasi": "berjalan", "catat_penugasan_evakuasi": "menunggu izin"},
    )
    assert "Selesai · 753 ms" in live
    assert "Sedang memanggil: <strong>Cek Armada Evakuasi</strong>" in live
    assert 'data-state="awaiting_confirmation"' in live


def test_app_exposes_stop_button_and_agent_status_strip(tmp_path: Path):
    from app import build_app, render_agent_status_html
    from src.ui.backend_bridge import DashboardService
    from tests.test_app_gradio import _AppStubRetriever

    service = DashboardService(db_path=tmp_path / "ui.db", api_key="", retriever=_AppStubRetriever())
    demo, _ = build_app(service=service)
    elem_ids = {getattr(c, "elem_id", None) for c in demo.blocks.values()}
    assert {"cmd-stop-btn", "agent-status-slot", "cmd-send-btn"} <= elem_ids

    stop_btn = next(c for c in demo.blocks.values() if getattr(c, "elem_id", None) == "cmd-stop-btn")
    stop_deps = [
        dep for dep in demo.config["dependencies"]
        if any(t[0] == stop_btn._id for t in dep.get("targets", []))
    ]
    cancelled_ids = {cid for dep in stop_deps for cid in (dep.get("cancels") or [])}
    assert len(cancelled_ids) >= 4, "tombol Hentikan harus membatalkan event chat (klik/enter) dan HITL"

    html_out = render_agent_status_html("Menjalankan <alat>", "running")
    assert "is-running" in html_out and "&lt;alat&gt;" in html_out and 'aria-live="polite"' in html_out


# ---------------------------------------------------------------------------
# 5. Stability: blockade-isolated zones and step-budget exhaustion
# ---------------------------------------------------------------------------


def _matrix_with_isolated_zone(tmp_path: Path, isolate_all: bool = False) -> Path:
    base = json.loads((Path(__file__).resolve().parent.parent / "data" / "distance_matrix.json").read_text(encoding="utf-8"))
    for i in range(len(base["danger_ids"])):
        if isolate_all or i == 0:
            base["time_min"][i] = [None] * len(base["shelter_ids"])
            base["distance_m"][i] = [None] * len(base["shelter_ids"])
    out = tmp_path / "matrix_isolated.json"
    out.write_text(json.dumps(base), encoding="utf-8")
    return out


def test_ga_tool_excludes_blockade_isolated_zone_and_reports_it(tmp_path: Path):
    from src.mcp_server import handle_optimasi_alokasi_armada

    matrix = _matrix_with_isolated_zone(tmp_path)
    isolated_id = json.loads(matrix.read_text(encoding="utf-8"))["danger_ids"][0]
    raw = handle_optimasi_alokasi_armada(num_trucks=5, truck_capacity=600, matrix_path=matrix)
    res = json.loads(raw)
    assert "Infinity" not in raw
    assert res["ok"] is True
    assert res["data"]["is_feasible"] is True
    assert res["data"]["unreachable_zones"][0]["danger_point"] == isolated_id
    assert isolated_id in res["data"]["warning"]
    assert all(isolated_id not in plan["danger_zones"] for plan in res["data"]["plan"].values())


def test_ga_tool_reports_all_zones_unreachable_without_suggesting_more_trucks(tmp_path: Path):
    from src.mcp_server import handle_optimasi_alokasi_armada

    res = json.loads(handle_optimasi_alokasi_armada(matrix_path=_matrix_with_isolated_zone(tmp_path, isolate_all=True)))
    assert res["ok"] is False
    assert res["error"]["code"] == "ALL_ZONES_UNREACHABLE"
    assert "Jangan mengulang optimasi" in res["error"]["suggestion"]


def test_react_agent_synthesizes_final_answer_when_step_budget_exhausted():
    from src.react_loop import ReActAgent

    class _StubbornBrain:
        model_used = "stub"

        def __init__(self):
            self.calls = 0
            self.saw_budget_notice = False

        async def next_decision(self, user_query, tools, history, conversation_history=None):
            self.calls += 1
            if history and history[-1].get("type") == "budget_exhausted":
                self.saw_budget_notice = True
                return {"thought": "Rangkum", "action": "final_answer", "final_answer": "Armada READY 4 unit; optimasi belum feasible, mohon tinjau blokade."}
            return {"thought": "Coba lagi", "action": "cek_armada_evakuasi", "action_input": {"status": "READY", "n": self.calls}}

    brain = _StubbornBrain()
    agent = ReActAgent(brain=brain, tool_client=_FakeToolClient(), max_steps=3)
    res = asyncio.run(agent.run("Cek armada"))
    assert brain.saw_budget_notice is True
    assert res.status == "completed"
    assert res.final_answer.startswith("Armada READY 4 unit")
    assert len(res.steps) == 3
    assert "{" not in res.final_answer


def test_gemini_brain_retries_malformed_empty_json_response(monkeypatch):
    import src.agent_core as agent_core

    monkeypatch.setattr(agent_core.time, "sleep", lambda *_: None)
    valid = json.dumps({"thought": "ok", "action": "final_answer", "final_answer": "Siap."})

    class _FlakyModels:
        def __init__(self):
            self.calls = 0

        def generate_content(self, **_: Any):
            self.calls += 1
            return SimpleNamespace(text="" if self.calls == 1 else valid)

    models = _FlakyModels()
    brain = _brain_with(models)  # type: ignore[arg-type]
    decision = asyncio.run(brain.next_decision("q", [], []))
    assert decision["final_answer"] == "Siap."
    assert models.calls == 2


def test_react_agent_keeps_tool_results_when_llm_fails_mid_run():
    from src.react_loop import ReActAgent

    class _BrainDiesAfterFirstTool:
        model_used = "stub"

        def __init__(self):
            self.calls = 0

        async def next_decision(self, user_query, tools, history):
            self.calls += 1
            if self.calls == 1:
                return {"thought": "cek", "action": "cek_armada_evakuasi", "action_input": {}}
            raise RuntimeError("Semua kandidat model Gemini gagal: MALFORMED_RESPONSE")

    events: List[Dict[str, Any]] = []
    res = asyncio.run(
        ReActAgent(brain=_BrainDiesAfterFirstTool(), tool_client=_FakeToolClient(), max_steps=4).run(
            "Cek armada", on_event=events.append
        )
    )
    assert len(res.steps) == 1 and res.steps[0].ok
    assert "cek_armada_evakuasi" in res.final_answer and "berhasil" in res.final_answer
    assert any(ev["type"] == "llm_error" for ev in events)


def test_persistent_mcp_manager_closes_client_from_another_task_without_cancel_scope_error(monkeypatch):
    import anyio
    import src.ui.mcp_manager as mgr_mod

    class _TaskGroupClient:
        """Mimics mcp stdio_client: an anyio task group that must exit in the task that entered it."""

        def __init__(self, db_path=None):
            self._session = None

        async def __aenter__(self):
            self._tg = anyio.create_task_group()
            await self._tg.__aenter__()
            self._session = object()
            return self

        async def __aexit__(self, *exc):
            self._session = None
            return await self._tg.__aexit__(*exc)

    monkeypatch.setattr(mgr_mod, "MCPToolClient", _TaskGroupClient)
    loop_errors: List[Dict[str, Any]] = []

    async def _scenario():
        asyncio.get_running_loop().set_exception_handler(lambda _l, ctx: loop_errors.append(ctx))
        manager = mgr_mod.PersistentMCPManager()
        first = await asyncio.create_task(manager.get_client())   # opened in request task A
        again = await asyncio.create_task(manager.get_client())   # reused from request task B
        assert first is again and manager.connected
        await asyncio.create_task(manager.reset())                # closed from request task C
        assert manager.connected is False
        fresh = await manager.get_client()
        assert fresh is not first
        await manager.reset()

    asyncio.run(_scenario())
    assert loop_errors == []


# ---------------------------------------------------------------------------
# 6. Multi-turn grounding: follow-ups may cite sources verified in earlier turns
# ---------------------------------------------------------------------------

_PRIOR_CHUNKS = _SOP_RESULT["data"]["results"]


def _single_answer_agent(answer: str, extra_decisions: List[Dict[str, Any]] | None = None, tool_results=None):
    from src.react_loop import ReActAgent

    decisions = list(extra_decisions or []) + [{"thought": "jawab", "action": "final_answer", "final_answer": answer}]
    return ReActAgent(
        brain=_StreamingFakeBrain(decisions), tool_client=_FakeToolClient(tool_results or {}), max_steps=4
    )


def test_follow_up_citing_previous_turn_source_is_grounded_without_new_search():
    agent = _single_answer_agent("Ringkasnya: TES di atas elevasi rendaman [Sumber: TES.pdf, Hal. 4].")
    res = asyncio.run(agent.run("Ringkas jawaban tadi", prior_rag_chunks=_PRIOR_CHUNKS))
    assert res.status == "completed"
    assert res.grounding.is_grounded is True
    assert [(c.source_file, c.page_number) for c in res.grounding.valid_citations] == [("TES.pdf", 4)]
    # a fabricated page is still rejected: the agent gets one grounding-correction retry, then it is flagged
    fabricated = {"thought": "jawab", "action": "final_answer", "final_answer": "Lihat [Sumber: TES.pdf, Hal. 99]."}
    bad_agent = _single_answer_agent("Lihat [Sumber: TES.pdf, Hal. 99].", extra_decisions=[fabricated])
    bad = asyncio.run(bad_agent.run("Ringkas", prior_rag_chunks=_PRIOR_CHUNKS))
    assert bad.self_correction_count == 1
    assert bad.grounding.is_grounded is False


def test_carried_sources_do_not_force_citations_or_weaken_ood_refusal():
    from src.grounding import SAFE_OOD_REFUSAL_TEMPLATE

    ops = asyncio.run(
        _single_answer_agent(
            "Armada READY tersedia 4 unit.",
            extra_decisions=[{"thought": "cek", "action": "cek_armada_evakuasi", "action_input": {}}],
        ).run("Berapa armada siap?", prior_rag_chunks=_PRIOR_CHUNKS)
    )
    assert ops.grounding.is_grounded is True and ops.grounding.missing_citations is False

    ood = asyncio.run(
        _single_answer_agent(
            "Harga emas hari ini Rp1 juta.",
            extra_decisions=[{"thought": "cek", "action": "cari_dokumen_sop", "action_input": {"query": "harga emas"}}],
            tool_results={"cari_dokumen_sop": {"ok": True, "data": {"status": "rejected_out_of_domain", "results": []}}},
        ).run("Harga emas?", prior_rag_chunks=_PRIOR_CHUNKS)
    )
    assert ood.final_answer == SAFE_OOD_REFUSAL_TEMPLATE


def test_chat_service_keeps_previous_sources_inspectable_for_follow_up(tmp_path: Path):
    from src.ui.chat_service import AgentChatService

    agent = _single_answer_agent("Ringkas: TES di atas elevasi rendaman [Sumber: TES.pdf, Hal. 4].")
    svc = AgentChatService(db_path=tmp_path / "m.db", api_key_fn=lambda: "")
    history = [{"role": "user", "content": "Syarat TES?"}, {"role": "assistant", "content": _GROUNDED_ANSWER}]

    async def _run():
        return [
            fr
            async for fr in svc._drive_agent_stream(
                base_history=history,
                user_message="Ringkas jawaban tadi",
                agent=agent,
                coro_factory=lambda cb: agent.run("Ringkas", chat_history=history, on_event=cb, prior_rag_chunks=_PRIOR_CHUNKS),
                carry_chunks=_PRIOR_CHUNKS,
            )
        ]

    final = asyncio.run(_run())[-1]
    assert final.status_label == "Selesai · Terverifikasi"
    assert final.grounding_dict.get("carried_sources") is True
    assert final.citation_choices and "TES" in final.citation_choices[0]
    assert "Giliran Sebelumnya" in final.citation_panel_html


def test_connection_failure_keeps_question_and_offers_recovery(tmp_path: Path):
    """MCP/LLM connection loss: alert, recovery kind and the unprocessed question returned to the composer."""
    from src.ui.chat_service import AgentChatService, classify_agent_error, message_text

    class _BrokenManager:
        connected = False

        async def get_client(self):
            raise ConnectionError("MCP stdio server tidak dapat dihubungi")

        async def reset(self):
            return None

    svc = AgentChatService(db_path=tmp_path / "conn.db", api_key_fn=lambda: "test-key-not-real")
    svc.mcp_manager = _BrokenManager()

    async def _run():
        return [fr async for fr in svc.stream_chat("Status shelter Museum Tsunami?", [])]

    frames = asyncio.run(_run())
    last = frames[-1]
    assert last.error_kind == "disconnected"
    assert last.restore_input == "Status shelter Museum Tsunami?"
    assert "pertanyaan disimpan" in last.status_label
    assert last.pending_confirmation is None
    assert 'role="alert"' in message_text(last.chatbot_messages[-1])

    assert classify_agent_error(RuntimeError("429 RESOURCE_EXHAUSTED")) == "quota"
    assert classify_agent_error(ValueError("format tidak dikenal")) == "error"
