"""ReAct agent orchestrator integrating Gemini API, ChromaDB RAG, and FastMCP tools."""

from __future__ import annotations

import argparse
import asyncio
from dataclasses import dataclass
import json
import os
import re
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from dotenv import load_dotenv
from google import genai
from google.genai import types

from src.bpbd_db import BPBDDatabase
from src.grounding import (
    SAFE_OOD_REFUSAL_TEMPLATE,
    GroundingReport,
    verify_grounding,
)
from src.mcp_client import MCPToolClient, ToolClientProtocol

load_dotenv(override=True)

_FALLBACK_GEMINI_MODELS = ("gemini-3.5-flash-lite", "gemini-3.5-flash")
_JSON_FENCE_RE = re.compile(r"```(?:json)?\s*(\{.*\})\s*```", re.DOTALL)
_RETRY_DELAY_RE = re.compile(r"retry in (\d+(?:\.\d+)?)s", re.IGNORECASE)
_RETRYABLE_TOKENS = (
    "404",
    "429",
    "503",
    "504",
    "NOT_FOUND",
    "UNAVAILABLE",
    "RESOURCE_EXHAUSTED",
    "DEADLINE_EXCEEDED",
)


@dataclass(frozen=True)
class ReActStep:
    """Single Thought -> Action -> Observation trace entry."""

    step_number: int
    thought: str
    action: str
    action_input: Dict[str, Any]
    observation: Dict[str, Any]
    ok: bool
    self_correction: bool
    latency_ms: float

    def to_dict(self) -> Dict[str, Any]:
        return {
            "step_number": self.step_number,
            "thought": self.thought,
            "action": self.action,
            "action_input": self.action_input,
            "observation": self.observation,
            "ok": self.ok,
            "self_correction": self.self_correction,
            "latency_ms": round(self.latency_ms, 2),
        }


@dataclass(frozen=True)
class AgentResponse:
    """Complete execution result and reasoning audit trace of a ReAct run."""

    query: str
    final_answer: str
    status: str
    steps: Tuple[ReActStep, ...]
    grounding: GroundingReport
    self_correction_count: int
    model_used: str
    total_latency_ms: float

    def to_dict(self) -> Dict[str, Any]:
        return {
            "query": self.query,
            "status": self.status,
            "model_used": self.model_used,
            "total_steps": len(self.steps),
            "self_correction_count": self.self_correction_count,
            "total_latency_ms": round(self.total_latency_ms, 2),
            "grounding": self.grounding.to_dict(),
            "steps": [step.to_dict() for step in self.steps],
            "final_answer": self.final_answer,
        }

    def format_transcript_markdown(self) -> str:
        lines = [
            f"**Query:** {self.query}",
            f"- **Status:** `{self.status}` | **Model:** `{self.model_used}` | "
            f"**Steps:** {len(self.steps)} | **Self-Corrections:** {self.self_correction_count} | "
            f"**Grounded:** `{self.grounding.is_grounded}` | **Latency:** {self.total_latency_ms:.1f} ms",
            "",
        ]
        for step in self.steps:
            flag = " *(Self-Correction)*" if step.self_correction else ""
            lines.append(f"**Step {step.step_number}{flag}** (`{step.latency_ms:.1f} ms`)")
            lines.append(f"- **Thought:** {step.thought}")
            lines.append(f"- **Action:** `{step.action}({json.dumps(step.action_input, ensure_ascii=False)})`")
            obs_preview = json.dumps(step.observation, ensure_ascii=False)
            if len(obs_preview) > 700:
                obs_preview = obs_preview[:700] + "..."
            lines.append(f"- **Observation (`ok={step.ok}`):** `{obs_preview}`")
            lines.append("")
        lines.append(f"**Final Answer:**\n{self.final_answer}")
        return "\n".join(lines)


def _extract_json_object(raw_text: str) -> Dict[str, Any]:
    cleaned = (raw_text or "").strip()
    fence_match = _JSON_FENCE_RE.search(cleaned)
    if fence_match:
        cleaned = fence_match.group(1).strip()
    else:
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start != -1 and end != -1 and end > start:
            cleaned = cleaned[start : end + 1]
    parsed = json.loads(cleaned)
    if not isinstance(parsed, dict):
        raise ValueError("Keputusan model harus berupa objek JSON.")
    return parsed


def _build_system_prompt(tools: List[Dict[str, Any]]) -> str:
    tool_lines = []
    for tool in tools:
        schema_str = json.dumps(tool.get("input_schema", {}), ensure_ascii=False)
        tool_lines.append(f"- `{tool['name']}`: {tool.get('description', '')}\n  Schema: {schema_str}")
    tools_block = "\n".join(tool_lines)

    return (
        "Anda adalah Agen Cerdas Pusdalops PB BPBD Kota Banda Aceh yang beroperasi memakai siklus ReAct "
        "(Thought -> Action -> Observation).\n"
        "Daftar alat MCP yang tersedia:\n"
        f"{tools_block}\n\n"
        "Aturan Wajib:\n"
        "1. Selalu keluarkan JSON valid tepat satu objek dengan skema:\n"
        '   {"thought": "penalaran ringkas", "action": "<nama_tool atau final_answer>", '
        '"action_input": {argumen_tool}, "final_answer": "jawaban lengkap saat action=final_answer"}\n'
        "2. Pilih alat secara efisien dan otonom:\n"
        "   - Pertanyaan SOP/regulasi/kriteria shelter murni: cukup panggil `cari_dokumen_sop`.\n"
        "   - Pertanyaan data armada/shelter/rute/optimasi/log: panggil alat operasional terkait.\n"
        "   - Skenario darurat gabungan: panggil alat operasional DAN `cari_dokumen_sop` secara berurutan.\n"
        "3. Self-Correction: jika `Observation` mengembalikan `ok: false`, baca `error.message`, "
        "`error.suggestion`, dan `error.valid_options`, lalu koreksi argumen (atau cek DB terlebih dahulu, "
        "misalnya `cek_armada_evakuasi`) dan panggil ulang alat.\n"
        "4. Grounded Citations: setiap fakta dari `cari_dokumen_sop` WAJIB menyertakan tag sitasi persis "
        "`[Sumber: <source_file>, Hal. <page_number>]` sesuai hasil observasi. JANGAN mengarang nama file atau halaman.\n"
        "5. Anti-Halusinasi & OOD: untuk setiap pertanyaan faktual atau informasi yang tidak tersedia di alat "
        "operasional, WAJIB verifikasi terlebih dahulu melalui `cari_dokumen_sop` sebelum menyimpulkan "
        "ada/tidaknya di korpus; jika `cari_dokumen_sop` mengembalikan status `rejected_out_of_domain` "
        "atau data tidak ada di observasi, langsung `final_answer` dengan penolakan sopan dan jujur tanpa mengarang fakta."
    )


class GeminiReActBrain:
    """Gemini SDK ReAct policy wrapper with automatic model fallback and JSON parsing."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        model_name: Optional[str] = None,
        temperature: float = 0.1,
    ):
        self.api_key = (api_key if api_key is not None else os.getenv("GEMINI_API_KEY", "")).strip()
        if not self.api_key:
            raise RuntimeError("GEMINI_API_KEY belum diset di environment atau .env.")
        self.configured_model = (model_name or os.getenv("GEMINI_MODEL", "gemini-2.5-flash")).strip()
        self.model_used = self.configured_model
        self.temperature = temperature
        self.client = genai.Client(
            api_key=self.api_key,
            http_options=types.HttpOptions(timeout=60_000),
        )

    def _candidate_models(self) -> List[str]:
        ordered: List[str] = []
        for candidate in (self.model_used, self.configured_model, *_FALLBACK_GEMINI_MODELS):
            if candidate and candidate not in ordered:
                ordered.append(candidate)
        return ordered

    def _call_gemini_sync(self, system_prompt: str, user_payload: str) -> Dict[str, Any]:
        last_error: Optional[Exception] = None
        max_attempts = 4
        for attempt in range(max_attempts):
            saw_rate_or_server_err = False
            for model in self._candidate_models():
                try:
                    response = self.client.models.generate_content(
                        model=model,
                        contents=user_payload,
                        config=types.GenerateContentConfig(
                            system_instruction=system_prompt,
                            temperature=self.temperature,
                            response_mime_type="application/json",
                        ),
                    )
                    self.model_used = model
                    return _extract_json_object(response.text or "")
                except Exception as exc:
                    last_error = exc
                    err_str = str(exc)
                    if any(tok in err_str for tok in _RETRYABLE_TOKENS):
                        if any(tok in err_str for tok in ("429", "503", "504", "RESOURCE_EXHAUSTED", "DEADLINE_EXCEEDED")):
                            saw_rate_or_server_err = True
                        continue
                    raise
            if attempt < max_attempts - 1 and saw_rate_or_server_err and last_error is not None:
                match = _RETRY_DELAY_RE.search(str(last_error))
                default_delay = min(20.0, 4.0 * (attempt + 1))
                delay = min(20.0, max(2.0, float(match.group(1)) + 1.0)) if match else default_delay
                time.sleep(delay)
                continue
            break
        raise RuntimeError(f"Semua kandidat model Gemini gagal: {last_error}")

    async def next_decision(
        self,
        user_query: str,
        tools: List[Dict[str, Any]],
        history: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        system_prompt = _build_system_prompt(tools)
        prompt_payload = json.dumps(
            {
                "user_query": user_query,
                "history": history,
                "instruction": "Tentukan langkah berikutnya (tool call atau final_answer) dalam JSON valid.",
            },
            ensure_ascii=False,
        )
        return await asyncio.to_thread(self._call_gemini_sync, system_prompt, prompt_payload)


class ReActAgent:
    """Autonomous Thought -> Action -> Observation orchestrator with loop guards and grounding."""

    def __init__(
        self,
        brain: Any,
        tool_client: ToolClientProtocol,
        max_steps: int = 8,
    ):
        self.brain = brain
        self.tool_client = tool_client
        self.max_steps = max(2, int(max_steps))

    async def run(self, query: str) -> AgentResponse:
        t0 = time.perf_counter()
        tools = await self.tool_client.list_tools()
        known_tool_names = {t["name"] for t in tools}

        steps: List[ReActStep] = []
        observations: List[Dict[str, Any]] = []
        history: List[Dict[str, Any]] = []
        seen_signatures: set[str] = set()
        prev_step_failed = False
        self_correction_count = 0
        grounding_corrected_once = False
        final_answer_text = ""
        status = "max_steps_reached"

        for _ in range(self.max_steps):
            decision = await self.brain.next_decision(query, tools, history)
            thought = str(decision.get("thought", "")).strip()
            action = str(decision.get("action", "")).strip()
            action_input = decision.get("action_input")
            if not isinstance(action_input, dict):
                action_input = {}

            if action == "final_answer":
                candidate = str(decision.get("final_answer") or thought).strip()
                report = verify_grounding(candidate, observations)
                if report.has_rag_rejected_only:
                    final_answer_text = SAFE_OOD_REFUSAL_TEMPLATE
                    status = "completed"
                    break
                if report.is_grounded or grounding_corrected_once:
                    final_answer_text = candidate
                    status = "completed"
                    break
                grounding_corrected_once = True
                self_correction_count += 1
                history.append(
                    {
                        "type": "grounding_feedback",
                        "issues": list(report.issues),
                        "allowed_citations": [
                            f"[Sumber: {c.source_file}, Hal. {c.page_number}]"
                            for c in report.allowed_citations
                        ],
                        "instruction": "Perbaiki final_answer agar hanya menggunakan sitasi terverifikasi di atas.",
                    }
                )
                continue

            if action not in known_tool_names:
                obs = {
                    "ok": False,
                    "error": {
                        "code": "UNKNOWN_TOOL",
                        "message": f"Alat '{action}' tidak tersedia pada server MCP.",
                        "suggestion": "Pilih nama alat yang valid dari daftar tools MCP.",
                        "valid_options": sorted(known_tool_names),
                    },
                }
                step_num = len(steps) + 1
                step = ReActStep(
                    step_number=step_num,
                    thought=thought,
                    action=action,
                    action_input=action_input,
                    observation=obs,
                    ok=False,
                    self_correction=prev_step_failed,
                    latency_ms=0.0,
                )
                if prev_step_failed:
                    self_correction_count += 1
                prev_step_failed = True
                steps.append(step)
                history.append(step.to_dict())
                continue

            call_sig = f"{action}:{json.dumps(action_input, sort_keys=True, ensure_ascii=False)}"
            if call_sig in seen_signatures:
                history.append(
                    {
                        "type": "loop_guard",
                        "message": (
                            f"Pemanggilan identik `{action}` sudah pernah dilakukan. "
                            "Gunakan hasil observasi yang ada untuk `final_answer` atau ubah argumen."
                        ),
                    }
                )
                break
            seen_signatures.add(call_sig)

            step_start = time.perf_counter()
            try:
                obs = await asyncio.wait_for(
                    self.tool_client.call_tool(action, action_input),
                    timeout=60.0,
                )
            except asyncio.TimeoutError:
                obs = {
                    "ok": False,
                    "error": {
                        "code": "TOOL_TIMEOUT",
                        "message": f"Pemanggilan alat '{action}' melebihi batas waktu 60 detik.",
                        "suggestion": "Sederhanakan parameter alat atau ulangi pemanggilan.",
                    },
                }
            step_latency = (time.perf_counter() - step_start) * 1000.0
            step_ok = bool(obs.get("ok", False))
            is_self_correction = prev_step_failed
            if is_self_correction:
                self_correction_count += 1

            step = ReActStep(
                step_number=len(steps) + 1,
                thought=thought,
                action=action,
                action_input=action_input,
                observation=obs,
                ok=step_ok,
                self_correction=is_self_correction,
                latency_ms=step_latency,
            )
            steps.append(step)
            observations.append({"tool_name": action, **obs})
            history.append(step.to_dict())
            prev_step_failed = not step_ok

        if not final_answer_text:
            report_check = verify_grounding("", observations)
            if report_check.has_rag_rejected_only:
                final_answer_text = SAFE_OOD_REFUSAL_TEMPLATE
                status = "completed"
            elif observations:
                last_obs = observations[-1]
                final_answer_text = (
                    "Batas langkah penalaran tercapai sebelum jawaban final tersusun. "
                    f"Observasi terakhir ({last_obs.get('tool_name')}): "
                    f"{json.dumps(last_obs.get('data') or last_obs.get('error'), ensure_ascii=False)}"
                )
            else:
                final_answer_text = "Agen tidak menghasilkan langkah alat apa pun."

        final_report = verify_grounding(final_answer_text, observations)
        if final_report.has_rag_rejected_only:
            final_answer_text = SAFE_OOD_REFUSAL_TEMPLATE
            final_report = verify_grounding(final_answer_text, observations)

        total_latency = (time.perf_counter() - t0) * 1000.0
        model_used = getattr(self.brain, "model_used", "unknown")
        return AgentResponse(
            query=query,
            final_answer=final_answer_text,
            status=status,
            steps=tuple(steps),
            grounding=final_report,
            self_correction_count=self_correction_count,
            model_used=model_used,
            total_latency_ms=total_latency,
        )


async def run_agent_query(
    query: str,
    db_path: Optional[Path | str] = None,
    max_steps: int = 8,
    reset_db: bool = False,
) -> AgentResponse:
    """Convenience runner connecting GeminiReActBrain to a real FastMCP stdio subprocess."""
    if reset_db:
        BPBDDatabase(db_path).initialize(reset=True)
    brain = GeminiReActBrain()
    async with MCPToolClient(db_path=db_path) as client:
        agent = ReActAgent(brain=brain, tool_client=client, max_steps=max_steps)
        return await agent.run(query)


def main() -> None:
    parser = argparse.ArgumentParser(description="Jalankan Agen ReAct BPBD Kota Banda Aceh (LLM + RAG + MCP)")
    parser.add_argument("--query", required=True, help="Pertanyaan atau perintah skenario untuk agen.")
    parser.add_argument("--db-path", default=None, help="Path SQLite operasional opsional.")
    parser.add_argument("--max-steps", type=int, default=8, help="Maksimum langkah ReAct.")
    parser.add_argument("--reset-db", action="store_true", help="Reset seed database operasional sebelum eksekusi.")
    args = parser.parse_args()

    res = asyncio.run(
        run_agent_query(
            query=args.query,
            db_path=args.db_path,
            max_steps=args.max_steps,
            reset_db=args.reset_db,
        )
    )
    print(res.format_transcript_markdown())


if __name__ == "__main__":
    main()
