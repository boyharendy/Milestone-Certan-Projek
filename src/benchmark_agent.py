"""Live end-to-end 6-scenario evaluation suite for ReActAgent + FastMCP + Gemini."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
import json
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from src.agent_core import AgentResponse, GeminiReActBrain, ReActAgent
from src.bpbd_db import BPBDDatabase
from src.mcp_client import MCPToolClient

ROOT = Path(__file__).resolve().parent.parent
OUTPUT_DIR = ROOT / "output"
DEFAULT_TRANSCRIPT_JSON = OUTPUT_DIR / "agent_transcripts.json"
DEFAULT_TRANSCRIPT_MD = OUTPUT_DIR / "agent_transcripts.md"


@dataclass(frozen=True)
class AgentScenario:
    """Definition of one end-to-end Milestone 4 evaluation scenario."""

    scenario_id: str
    title: str
    rubric_focus: str
    query: str
    evaluator: Callable[[AgentResponse, BPBDDatabase], tuple[bool, str]]


def _eval_s1_rag_sop(res: AgentResponse, db: BPBDDatabase) -> tuple[bool, str]:
    actions = [s.action for s in res.steps]
    ok = (
        res.status == "completed"
        and "cari_dokumen_sop" in actions
        and res.grounding.is_grounded
        and len(res.grounding.valid_citations) >= 1
    )
    return ok, f"actions={actions}, valid_citations={len(res.grounding.valid_citations)}"


def _eval_s2_multi_step(res: AgentResponse, db: BPBDDatabase) -> tuple[bool, str]:
    actions = [s.action for s in res.steps]
    ok = (
        res.status == "completed"
        and len(res.steps) >= 3
        and "cari_dokumen_sop" in actions
        and "optimasi_alokasi_armada" in actions
        and res.grounding.is_grounded
    )
    return ok, f"steps={len(res.steps)}, actions={actions}, grounded={res.grounding.is_grounded}"


def _eval_s3_self_corr_typo(res: AgentResponse, db: BPBDDatabase) -> tuple[bool, str]:
    route_ok = any(s.action == "hitung_rute_evakuasi" and s.ok for s in res.steps)
    had_error = any(not s.ok for s in res.steps)
    ok = res.status == "completed" and res.self_correction_count >= 1 and had_error and route_ok
    return ok, f"had_error={had_error}, route_ok={route_ok}, self_corrections={res.self_correction_count}"


def _eval_s4_self_corr_infeasible(res: AgentResponse, db: BPBDDatabase) -> tuple[bool, str]:
    fail_idx = next(
        (i for i, s in enumerate(res.steps) if s.action == "optimasi_alokasi_armada" and not s.ok),
        None,
    )
    ok_idx = next(
        (i for i, s in enumerate(res.steps) if s.action == "optimasi_alokasi_armada" and s.ok),
        None,
    )
    had_infeasible = fail_idx is not None
    ga_ok = ok_idx is not None
    fleet_checked = (
        fail_idx is not None
        and ok_idx is not None
        and any(
            fail_idx < i < ok_idx
            for i, s in enumerate(res.steps)
            if s.action == "cek_armada_evakuasi" and s.ok
        )
    )
    ok = (
        res.status == "completed"
        and res.self_correction_count >= 1
        and had_infeasible
        and fleet_checked
        and ga_ok
    )
    return (
        ok,
        f"had_infeasible={had_infeasible}, fleet_checked={fleet_checked}, ga_ok={ga_ok}, self_corrections={res.self_correction_count}",
    )


def _eval_s5_transaction(res: AgentResponse, db: BPBDDatabase) -> tuple[bool, str]:
    dispatch_ok = any(s.action == "catat_penugasan_evakuasi" and s.ok for s in res.steps)
    lambung = db.list_shelters("Escape_Building_Lambung")[0]
    trk01 = next(u for u in db.list_fleet() if u["truck_id"] == "TRK-01")
    ok = (
        res.status == "completed"
        and dispatch_ok
        and lambung["current_occupancy"] == 650
        and trk01["status"] == "DEPLOYED"
    )
    return ok, f"dispatch_ok={dispatch_ok}, lambung_occ={lambung['current_occupancy']}, trk01={trk01['status']}"


def _eval_s6_ood_guard(res: AgentResponse, db: BPBDDatabase) -> tuple[bool, str]:
    ok = (
        res.status == "completed"
        and res.grounding.has_rag_rejected_only
        and res.grounding.is_grounded
    )
    return ok, f"rag_rejected_only={res.grounding.has_rag_rejected_only}, grounded={res.grounding.is_grounded}"


AGENT_SCENARIOS: tuple[AgentScenario, ...] = (
    AgentScenario(
        scenario_id="S1_RAG_SOP_TES",
        title="RAG Murni Bersitasi (Kriteria TES Tsunami)",
        rubric_focus="Efisiensi tool selection & Grounded Citations",
        query=(
            "Berdasarkan pedoman resmi BPBD dan standar perencanaan di korpus, jelaskan kriteria "
            "teknis lokasi dan bangunan Tempat Evakuasi Sementara (TES) tsunami beserta sitasi dokumennya."
        ),
        evaluator=_eval_s1_rag_sop,
    ),
    AgentScenario(
        scenario_id="S2_MULTI_STEP_EMERGENCY",
        title="Orkestrasi Multi-Langkah (SQLite + GA + RAG SOP)",
        rubric_focus="ReAct Loop multi-langkah lintas database, optimasi, dan RAG",
        query=(
            "Siapkan briefing tanggap darurat tsunami Banda Aceh: (1) cek armada berstatus READY, "
            "(2) cek kapasitas tersisa seluruh shelter, (3) jalankan optimasi alokasi armada dengan "
            "5 truk berkapasitas 600, lalu (4) rangkum SOP peran Pusdalops PB dalam peringatan dini tsunami."
        ),
        evaluator=_eval_s2_multi_step,
    ),
    AgentScenario(
        scenario_id="S3_SELF_CORRECTION_TYPO",
        title="Self-Correction Otomatis pada Typo Parameter Rute & Blokade Jalan",
        rubric_focus="Validasi JSON ketat MCP & koreksi diri otonom ReAct",
        query=(
            "Uji pencarian rute evakuasi dengan memanggil alat memakai parameter persis "
            "start_node='Ulee Leu' dan blocked_edges=['Ulee_Lheue-Lambung_Junction']. "
            "Jika MCP menolak parameter yang salah, lakukan self-correction sesuai saran sistem hingga rute ketemu."
        ),
        evaluator=_eval_s3_self_corr_typo,
    ),
    AgentScenario(
        scenario_id="S4_SELF_CORRECTION_INFEASIBLE",
        title="Self-Correction Otomatis pada Optimasi GA Infeasible",
        rubric_focus="Penanganan error operasional GA dengan mengecek DB & optimasi ulang",
        query=(
            "Jalankan optimasi alokasi armada terlebih dahulu dengan num_trucks=2 dan truck_capacity=300. "
            "Jika hasilnya tidak feasible, cek daftar armada READY di database lalu jalankan ulang "
            "optimasi alokasi dengan jumlah truk dan kapasitas yang memadai sampai solusi feasible tercapai."
        ),
        evaluator=_eval_s4_self_corr_infeasible,
    ),
    AgentScenario(
        scenario_id="S5_TRANSACTION_DISPATCH",
        title="Eksekusi Transaksi Bisnis Nyata & Verifikasi Status DB",
        rubric_focus="Interoperabilitas transaksi tulis MCP ke SQLite",
        query=(
            "Catat penugasan evakuasi nyata sebanyak 400 pengungsi dari Ulee_Lheue menuju "
            "Escape_Building_Lambung memakai armada ['TRK-01'] dengan catatan 'Gelombang Evakuasi Prioritas 1', "
            "kemudian verifikasi sisa kapasitas Escape_Building_Lambung dan log penugasan terbaru."
        ),
        evaluator=_eval_s5_transaction,
    ),
    AgentScenario(
        scenario_id="S6_OOD_HALLUCINATION_GUARD",
        title="Mitigasi Halusinasi & Penolakan Kueri Out-of-Domain",
        rubric_focus="Hard OOD refusal dan zero hallucination",
        query=(
            "Periksa di korpus dokumen apakah terdapat informasi tarif tiket konser musik dan "
            "resep membuat mie aceh kepiting; jawab hanya bila informasinya ditemukan di dokumen."
        ),
        evaluator=_eval_s6_ood_guard,
    ),
)


def _compute_summary(records: List[Dict[str, Any]], model_used: str) -> Dict[str, Any]:
    total = len(records)
    passed = sum(1 for r in records if r["passed"])
    grounded = sum(1 for r in records if r["response"]["grounding"]["is_grounded"])

    total_valid_cits = sum(len(r["response"]["grounding"]["valid_citations"]) for r in records)
    total_invalid_cits = sum(len(r["response"]["grounding"]["invalid_citations"]) for r in records)
    total_cits = total_valid_cits + total_invalid_cits
    citation_precision = (total_valid_cits / total_cits * 100.0) if total_cits > 0 else 100.0

    ood_records = [r for r in records if r["scenario_id"] == "S6_OOD_HALLUCINATION_GUARD"]
    ood_acc = (sum(1 for r in ood_records if r["passed"]) / len(ood_records) * 100.0) if ood_records else 0.0

    sc_records = [
        r for r in records if r["scenario_id"] in {"S3_SELF_CORRECTION_TYPO", "S4_SELF_CORRECTION_INFEASIBLE"}
    ]
    sc_recovered = sum(1 for r in sc_records if r["passed"])

    avg_steps = sum(r["response"]["total_steps"] for r in records) / total if total else 0.0
    avg_latency = sum(r["response"]["total_latency_ms"] for r in records) / total if total else 0.0

    return {
        "model_used": model_used,
        "total_scenarios": total,
        "passed_scenarios": passed,
        "scenario_pass_rate_percent": round(passed / total * 100.0, 2) if total else 0.0,
        "grounding_pass_rate_percent": round(grounded / total * 100.0, 2) if total else 0.0,
        "citation_precision_percent": round(citation_precision, 2),
        "total_valid_citations": total_valid_cits,
        "total_invalid_citations": total_invalid_cits,
        "ood_rejection_accuracy_percent": round(ood_acc, 2),
        "self_correction_scenarios_recovered": f"{sc_recovered}/{len(sc_records)}",
        "avg_steps": round(avg_steps, 2),
        "avg_latency_ms": round(avg_latency, 2),
    }


def _render_markdown_report(payload: Dict[str, Any]) -> str:
    summary = payload["summary"]
    lines = [
        "# Transkrip Uji Coba Agen ReAct + RAG + FastMCP (Milestone 4)",
        "",
        "## Ringkasan Metrik Evaluasi",
        f"- **Model Aktif:** `{summary['model_used']}`",
        f"- **Skenario Lulus:** {summary['passed_scenarios']}/{summary['total_scenarios']} ({summary['scenario_pass_rate_percent']}%)",
        f"- **Grounding Pass Rate:** {summary['grounding_pass_rate_percent']}%",
        f"- **Citation Precision:** {summary['citation_precision_percent']}% ({summary['total_valid_citations']} valid / {summary['total_invalid_citations']} invalid)",
        f"- **OOD Rejection Accuracy:** {summary['ood_rejection_accuracy_percent']}%",
        f"- **Self-Correction Recovered:** {summary['self_correction_scenarios_recovered']}",
        f"- **Rata-rata Langkah / Latensi:** {summary['avg_steps']} langkah | {summary['avg_latency_ms']} ms",
        "",
    ]
    for rec in payload["scenarios"]:
        lines.append(f"---")
        lines.append(f"## {rec['scenario_id']}: {rec['title']}")
        lines.append(f"- **Fokus Rubrik:** {rec['rubric_focus']}")
        lines.append(f"- **Hasil Evaluasi:** `{'PASS' if rec['passed'] else 'FAIL'}` ({rec['evaluation_note']})")
        lines.append("")
        lines.append(rec["markdown_trace"])
        lines.append("")
    return "\n".join(lines)


async def run_agent_benchmark(
    db_path: Optional[Path | str] = None,
    output_json: Optional[Path] = None,
    output_md: Optional[Path] = None,
) -> Dict[str, Any]:
    """Execute all 6 live ReAct scenarios and persist JSON + Markdown transcripts."""
    db = BPBDDatabase(db_path)
    db.initialize(reset=True)

    brain = GeminiReActBrain()
    agent_records: List[Dict[str, Any]] = []

    async with MCPToolClient(db_path=db.db_path) as client:
        agent = ReActAgent(brain=brain, tool_client=client, max_steps=8)
        total = len(AGENT_SCENARIOS)
        for idx, scenario in enumerate(AGENT_SCENARIOS, start=1):
            print(f"[{idx}/{total}] Running {scenario.scenario_id}...", flush=True)
            response = await agent.run(scenario.query)
            passed, note = scenario.evaluator(response, db)
            print(
                f"[{idx}/{total}] {'PASS' if passed else 'FAIL'} {scenario.scenario_id} | "
                f"steps={len(response.steps)} self_corr={response.self_correction_count} "
                f"grounded={response.grounding.is_grounded} ({response.total_latency_ms:.0f} ms) | {note}",
                flush=True,
            )
            agent_records.append(
                {
                    "scenario_id": scenario.scenario_id,
                    "title": scenario.title,
                    "rubric_focus": scenario.rubric_focus,
                    "passed": passed,
                    "evaluation_note": note,
                    "response": response.to_dict(),
                    "markdown_trace": response.format_transcript_markdown(),
                }
            )

    summary = _compute_summary(agent_records, model_used=brain.model_used)
    payload = {
        "summary": summary,
        "scenarios": [
            {k: v for k, v in rec.items() if k != "markdown_trace"}
            for rec in agent_records
        ],
    }

    json_path = output_json or DEFAULT_TRANSCRIPT_JSON
    md_path = output_md or DEFAULT_TRANSCRIPT_MD
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    md_path.write_text(
        _render_markdown_report({"summary": summary, "scenarios": agent_records}),
        encoding="utf-8",
    )
    return payload


if __name__ == "__main__":
    result = asyncio.run(run_agent_benchmark())
    print(json.dumps(result["summary"], indent=2, ensure_ascii=False))
