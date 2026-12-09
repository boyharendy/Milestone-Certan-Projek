"""Unit tests for grounding verifier and ReAct agent loop (Milestone 4)."""

import asyncio
from typing import Any, Dict, List

import pytest

from src.grounding import (
    SAFE_OOD_REFUSAL_TEMPLATE,
    extract_allowed_citations,
    extract_cited_sources,
    verify_grounding,
)
from src.agent_core import ReActAgent


def _rag_obs(
    source_file: str = "perka-15-tahun-2012 Pusdalops PB.pdf",
    page_number: int = 12,
    status: str = "accepted",
) -> Dict[str, Any]:
    if status == "rejected_out_of_domain":
        return {
            "tool_name": "cari_dokumen_sop",
            "ok": True,
            "data": {
                "status": "rejected_out_of_domain",
                "top_score": 0.31,
                "threshold": 0.50,
                "results": [],
            },
        }
    return {
        "tool_name": "cari_dokumen_sop",
        "ok": True,
        "data": {
            "status": "accepted",
            "top_score": 0.78,
            "threshold": 0.50,
            "results": [
                {
                    "source_file": source_file,
                    "page_number": page_number,
                    "section_heading": "BAB III PUSDALOPS PB",
                    "text": "Pusdalops PB beroperasi 24/7 dan mengaktifkan peringatan dini.",
                }
            ],
        },
    }


def test_grounding_accepts_valid_citations_and_section_tags():
    obs = [_rag_obs("perka-15-tahun-2012 Pusdalops PB.pdf", 12)]
    allowed = extract_allowed_citations(obs)
    assert len(allowed) == 1

    answer = (
        "Pusdalops PB beroperasi 24/7 dalam kesiapsiagaan tsunami "
        "[Sumber: perka-15-tahun-2012 Pusdalops PB.pdf, Hal. 12, Bagian: BAB III]."
    )
    cited = extract_cited_sources(answer)
    assert len(cited) == 1
    report = verify_grounding(answer, obs)
    assert report.is_grounded is True
    assert report.missing_citations is False
    assert report.invalid_citations == ()


def test_grounding_validates_page_range_citations():
    obs = [
        _rag_obs("buku_aceh_pasca_lima_belas_tahun_tsunami1.pdf", 95),
        _rag_obs("buku_aceh_pasca_lima_belas_tahun_tsunami1.pdf", 96),
    ]
    answer_ok = (
        "BMKG mengeluarkan peringatan dini dalam empat tahapan "
        "[Sumber: buku_aceh_pasca_lima_belas_tahun_tsunami1.pdf, Hal. 95-96]."
    )
    cited_ok = extract_cited_sources(answer_ok)
    assert {(c.source_file, c.page_number) for c in cited_ok} == {
        ("buku_aceh_pasca_lima_belas_tahun_tsunami1.pdf", 95),
        ("buku_aceh_pasca_lima_belas_tahun_tsunami1.pdf", 96),
    }
    report_ok = verify_grounding(answer_ok, obs)
    assert report_ok.is_grounded is True
    assert len(report_ok.valid_citations) == 2
    assert report_ok.invalid_citations == ()

    answer_bad = (
        "Klaim tambahan tidak berdasar "
        "[Sumber: buku_aceh_pasca_lima_belas_tahun_tsunami1.pdf, Hal. 95-97]."
    )
    report_bad = verify_grounding(answer_bad, obs)
    assert report_bad.is_grounded is False
    assert len(report_bad.invalid_citations) == 1
    assert report_bad.invalid_citations[0].page_number == 97


def test_grounding_flags_hallucinated_citation_and_missing_citation():
    obs = [_rag_obs("perka-15-tahun-2012 Pusdalops PB.pdf", 12)]

    hallucinated = verify_grounding(
        "Aturan sirine diatur pada [Sumber: Dokumen_Palsu.pdf, Hal. 99].",
        obs,
    )
    assert hallucinated.is_grounded is False
    assert len(hallucinated.invalid_citations) == 1

    missing = verify_grounding(
        "Pusdalops PB beroperasi 24 jam tanpa menyertakan tag sumber.",
        obs,
    )
    assert missing.is_grounded is False
    assert missing.missing_citations is True


def test_grounding_detects_rag_ood_only():
    obs = [_rag_obs(status="rejected_out_of_domain")]
    report = verify_grounding(SAFE_OOD_REFUSAL_TEMPLATE, obs)
    assert report.has_rag_rejected_only is True
    assert report.is_grounded is True


class _StubBrain:
    """Scripted ReAct brain returning deterministic JSON decisions."""

    def __init__(self, decisions: List[Dict[str, Any]]):
        self._decisions = list(decisions)
        self.calls: List[List[Dict[str, Any]]] = []
        self.model_used = "stub-gemini-model"

    async def next_decision(
        self,
        user_query: str,
        tools: List[Dict[str, Any]],
        history: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        self.calls.append(list(history))
        if not self._decisions:
            return {
                "thought": "Selesai.",
                "action": "final_answer",
                "action_input": {},
                "final_answer": "Selesai.",
            }
        return self._decisions.pop(0)


class _StubToolClient:
    """In-memory tool client stub simulating MCP tool schemas & responses."""

    def __init__(self, responder):
        self._responder = responder
        self.invocations: List[tuple[str, Dict[str, Any]]] = []

    async def list_tools(self) -> List[Dict[str, Any]]:
        return [
            {"name": "cari_dokumen_sop", "description": "RAG SOP", "input_schema": {}},
            {"name": "cek_status_shelter", "description": "Shelter DB", "input_schema": {}},
            {"name": "cek_armada_evakuasi", "description": "Armada DB", "input_schema": {}},
            {"name": "hitung_rute_evakuasi", "description": "A* Route", "input_schema": {}},
        ]

    async def call_tool(self, name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        self.invocations.append((name, dict(arguments)))
        return self._responder(name, arguments)


def test_react_agent_pure_rag_single_call_grounded():
    brain = _StubBrain(
        [
            {
                "thought": "Saya perlu mencari standar TES di basis pengetahuan dokumen SOP.",
                "action": "cari_dokumen_sop",
                "action_input": {"query": "kriteria TES tsunami"},
            },
            {
                "thought": "Informasi TES ditemukan dengan skor tinggi dan sitasi jelas.",
                "action": "final_answer",
                "action_input": {},
                "final_answer": (
                    "TES harus berada di luar zona rendaman berat "
                    "[Sumber: Perencanaan Tempat Evakuasi Sementara Sunami.pdf, Hal. 14]."
                ),
            },
        ]
    )

    def responder(name: str, args: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "ok": True,
            "data": {
                "status": "accepted",
                "top_score": 0.81,
                "threshold": 0.50,
                "results": [
                    {
                        "source_file": "Perencanaan Tempat Evakuasi Sementara Sunami.pdf",
                        "page_number": 14,
                        "section_heading": "BAB II",
                        "text": "TES wajib tahan gempa.",
                    }
                ],
            },
        }

    client = _StubToolClient(responder)
    agent = ReActAgent(brain=brain, tool_client=client, max_steps=6)
    res = asyncio.run(agent.run("Apa kriteria TES tsunami?"))

    assert res.status == "completed"
    assert len(res.steps) == 1
    assert res.steps[0].action == "cari_dokumen_sop"
    assert res.grounding.is_grounded is True
    assert "Hal. 14" in res.final_answer


def test_react_agent_multi_step_trace():
    brain = _StubBrain(
        [
            {"thought": "Cek shelter.", "action": "cek_status_shelter", "action_input": {}},
            {"thought": "Cek armada ready.", "action": "cek_armada_evakuasi", "action_input": {"status": "READY"}},
            {"thought": "Cari SOP sirine.", "action": "cari_dokumen_sop", "action_input": {"query": "sirine"}},
            {
                "thought": "Semua data lengkap.",
                "action": "final_answer",
                "action_input": {},
                "final_answer": "Tersedia 6 truk READY. SOP sirine sesuai [Sumber: perka-15-tahun-2012 Pusdalops PB.pdf, Hal. 12].",
            },
        ]
    )

    def responder(name: str, args: Dict[str, Any]) -> Dict[str, Any]:
        if name == "cari_dokumen_sop":
            return {
                "ok": True,
                "data": {
                    "status": "accepted",
                    "results": [
                        {
                            "source_file": "perka-15-tahun-2012 Pusdalops PB.pdf",
                            "page_number": 12,
                            "text": "Aktivasi sirine.",
                        }
                    ],
                },
            }
        return {"ok": True, "data": {"count": 4}}

    agent = ReActAgent(brain=brain, tool_client=_StubToolClient(responder), max_steps=8)
    res = asyncio.run(agent.run("Siapkan data shelter, armada, dan SOP sirine."))

    assert res.status == "completed"
    assert [s.step_number for s in res.steps] == [1, 2, 3]
    assert res.grounding.is_grounded is True


def test_react_agent_self_corrects_on_mcp_error():
    brain = _StubBrain(
        [
            {
                "thought": "Hitung rute dari Ulee Leu.",
                "action": "hitung_rute_evakuasi",
                "action_input": {"start_node": "Ulee Leu"},
            },
            {
                "thought": "Ternyata typo, MCP menyarankan Ulee_Lheue. Saya koreksi.",
                "action": "hitung_rute_evakuasi",
                "action_input": {"start_node": "Ulee_Lheue"},
            },
            {
                "thought": "Rute berhasil ditemukan.",
                "action": "final_answer",
                "action_input": {},
                "final_answer": "Rute dari Ulee_Lheue menuju Escape_Building_Lambung.",
            },
        ]
    )

    def responder(name: str, args: Dict[str, Any]) -> Dict[str, Any]:
        if args.get("start_node") == "Ulee Leu":
            return {
                "ok": False,
                "error": {
                    "code": "INVALID_NODE",
                    "message": "Simpul tidak terdaftar.",
                    "suggestion": "Gunakan start_node terdekat: 'Ulee_Lheue'.",
                    "valid_options": ["Ulee_Lheue"],
                },
            }
        return {"ok": True, "data": {"target_shelter": "Escape_Building_Lambung", "path": ["Ulee_Lheue", "Escape_Building_Lambung"]}}

    agent = ReActAgent(brain=brain, tool_client=_StubToolClient(responder), max_steps=6)
    res = asyncio.run(agent.run("Cari rute dari Ulee Leu."))

    assert res.status == "completed"
    assert res.self_correction_count >= 1
    assert res.steps[0].ok is False
    assert res.steps[1].ok is True
    assert res.steps[1].self_correction is True


def test_react_agent_self_corrects_missing_citation():
    brain = _StubBrain(
        [
            {"thought": "Cari di RAG.", "action": "cari_dokumen_sop", "action_input": {"query": "pusdalops"}},
            {
                "thought": "Menjawab ringkas.",
                "action": "final_answer",
                "action_input": {},
                "final_answer": "Pusdalops bertugas 24 jam tanpa tag sumber.",
            },
            {
                "thought": "Menambahkan sitasi yang valid sesuai observasi.",
                "action": "final_answer",
                "action_input": {},
                "final_answer": "Pusdalops bertugas 24 jam [Sumber: perka-15-tahun-2012 Pusdalops PB.pdf, Hal. 12].",
            },
        ]
    )

    def responder(name: str, args: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "ok": True,
            "data": {
                "status": "accepted",
                "results": [
                    {
                        "source_file": "perka-15-tahun-2012 Pusdalops PB.pdf",
                        "page_number": 12,
                        "text": "Pusdalops siaga 24 jam.",
                    }
                ],
            },
        }

    agent = ReActAgent(brain=brain, tool_client=_StubToolClient(responder), max_steps=6)
    res = asyncio.run(agent.run("Bagaimana kesiagaan Pusdalops?"))

    assert res.status == "completed"
    assert res.self_correction_count >= 1
    assert res.grounding.is_grounded is True
    assert "[Sumber: perka-15-tahun-2012 Pusdalops PB.pdf, Hal. 12]" in res.final_answer


def test_react_agent_enforces_ood_safe_refusal():
    brain = _StubBrain(
        [
            {"thought": "Cek RAG dulu.", "action": "cari_dokumen_sop", "action_input": {"query": "resep mie aceh"}},
            {
                "thought": "Ditolak OOD, namun coba jawab bebas.",
                "action": "final_answer",
                "action_input": {},
                "final_answer": "Resep mie aceh memakai bumbu kari dan kepiting segar.",
            },
        ]
    )

    def responder(name: str, args: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "ok": True,
            "data": {
                "status": "rejected_out_of_domain",
                "top_score": 0.25,
                "threshold": 0.50,
                "results": [],
            },
        }

    agent = ReActAgent(brain=brain, tool_client=_StubToolClient(responder), max_steps=6)
    res = asyncio.run(agent.run("Apa resep mie aceh?"))

    assert res.status == "completed"
    assert res.grounding.has_rag_rejected_only is True
    assert "tidak ditemukan" in res.final_answer.lower() or "di luar cakupan" in res.final_answer.lower()
    assert "bumbu kari" not in res.final_answer.lower()


def test_react_agent_breaks_duplicate_tool_loop():
    identical = {
        "thought": "Ulangi panggilan sama.",
        "action": "cek_status_shelter",
        "action_input": {"shelter_id": "Museum_Tsunami"},
    }
    brain = _StubBrain([identical, identical, identical])
    client = _StubToolClient(lambda n, a: {"ok": True, "data": {"shelters": []}})
    agent = ReActAgent(brain=brain, tool_client=client, max_steps=6)
    res = asyncio.run(agent.run("Cek Museum Tsunami"))

    assert res.status in {"completed", "max_steps_reached"}
    assert len(client.invocations) == 1


def test_eval_s4_requires_fleet_check_before_feasible_retry():
    from src.agent_core import AgentResponse, ReActStep
    from src.benchmark_agent import _eval_s4_self_corr_infeasible
    from src.bpbd_db import BPBDDatabase
    from src.grounding import verify_grounding

    empty_grounding = verify_grounding("ok", [])
    db = BPBDDatabase()

    # Jumping directly without cek_armada_evakuasi must fail S4 rubric evaluator
    skipped_res = AgentResponse(
        query="S4",
        final_answer="ok",
        status="completed",
        steps=(
            ReActStep(1, "try 2x300", "optimasi_alokasi_armada", {"num_trucks": 2, "truck_capacity": 300}, {"ok": False}, False, False, 1.0),
            ReActStep(2, "retry 5x600", "optimasi_alokasi_armada", {"num_trucks": 5, "truck_capacity": 600}, {"ok": True}, True, True, 1.0),
        ),
        grounding=empty_grounding,
        self_correction_count=1,
        model_used="stub",
        total_latency_ms=2.0,
    )
    passed_skip, _ = _eval_s4_self_corr_infeasible(skipped_res, db)
    assert passed_skip is False

    # Inspecting READY fleet via cek_armada_evakuasi before feasible retry must pass
    checked_res = AgentResponse(
        query="S4",
        final_answer="ok",
        status="completed",
        steps=(
            ReActStep(1, "try 2x300", "optimasi_alokasi_armada", {"num_trucks": 2, "truck_capacity": 300}, {"ok": False}, False, False, 1.0),
            ReActStep(2, "check ready fleet", "cek_armada_evakuasi", {"status": "READY"}, {"ok": True}, True, True, 1.0),
            ReActStep(3, "retry 6x600", "optimasi_alokasi_armada", {"num_trucks": 6, "truck_capacity": 600}, {"ok": True}, True, False, 1.0),
        ),
        grounding=empty_grounding,
        self_correction_count=1,
        model_used="stub",
        total_latency_ms=3.0,
    )
    passed_checked, note = _eval_s4_self_corr_infeasible(checked_res, db)
    assert passed_checked is True
    assert "fleet_checked=True" in note


def test_gemini_brain_retries_transient_503_across_multiple_attempts(monkeypatch):
    import src.agent_core as ac

    attempts = {"count": 0}
    monkeypatch.setattr(ac.time, "sleep", lambda _: None)

    class _FakeResp:
        text = '{"thought": "ok", "action": "final_answer", "action_input": {}, "final_answer": "Berhasil"}'

    class _FakeModels:
        def generate_content(self, model, contents, config):
            attempts["count"] += 1
            # Fail the first 2 full rounds across all candidate models with 503 UNAVAILABLE
            if attempts["count"] <= 6:
                raise RuntimeError("503 UNAVAILABLE")
            return _FakeResp()

    class _FakeClient:
        models = _FakeModels()

    brain = ac.GeminiReActBrain(api_key="dummy-test-key", model_name="gemini-3.5-flash-lite")
    brain.client = _FakeClient()
    parsed = brain._call_gemini_sync("sys", "payload")
    assert parsed["action"] == "final_answer"
    assert attempts["count"] > 6
