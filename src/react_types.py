"""Data structures, prompt builders, and JSON/history helpers for the ReAct loop."""

from __future__ import annotations

from dataclasses import dataclass
import json
import re
from typing import Any, Dict, List, Optional, Sequence, Tuple

from src.grounding import GroundingReport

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
    pending_confirmation: Optional[Dict[str, Any]] = None

    def to_dict(self) -> Dict[str, Any]:
        payload: Dict[str, Any] = {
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
        if self.pending_confirmation is not None:
            payload["pending_confirmation"] = self.pending_confirmation
        return payload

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


_STREAM_ACTION_FINAL_RE = re.compile(r'"action"\s*:\s*"final_answer"')
_STREAM_FINAL_KEY_RE = re.compile(r'"final_answer"\s*:\s*"')
_JSON_SIMPLE_ESCAPES = {'"': '"', "\\": "\\", "/": "/", "b": "\b", "f": "\f", "n": "\n", "r": "\r", "t": "\t"}


def extract_streaming_final_answer(buffer: str) -> Optional[str]:
    """Decode the (possibly incomplete) `final_answer` string from a partially streamed JSON decision.

    Returns None while the buffer does not yet declare `"action": "final_answer"` or the
    `final_answer` string has not started; otherwise returns every character decoded so far.
    Incomplete escape sequences at the end of the buffer are held back until more tokens arrive.
    """
    if not buffer or not _STREAM_ACTION_FINAL_RE.search(buffer):
        return None
    match = _STREAM_FINAL_KEY_RE.search(buffer)
    if not match:
        return None
    out: List[str] = []
    i = match.end()
    n = len(buffer)
    while i < n:
        ch = buffer[i]
        if ch == '"':
            break
        if ch != "\\":
            out.append(ch)
            i += 1
            continue
        if i + 1 >= n:
            break
        nxt = buffer[i + 1]
        if nxt != "u":
            out.append(_JSON_SIMPLE_ESCAPES.get(nxt, nxt))
            i += 2
            continue
        hex_digits = buffer[i + 2 : i + 6]
        if len(hex_digits) < 4:
            break
        try:
            code = int(hex_digits, 16)
        except ValueError:
            i += 6
            continue
        if 0xD800 <= code <= 0xDBFF:
            low = buffer[i + 6 : i + 12]
            if len(low) < 6:
                break
            if low.startswith("\\u"):
                try:
                    low_code = int(low[2:], 16)
                except ValueError:
                    low_code = 0
                if 0xDC00 <= low_code <= 0xDFFF:
                    out.append(chr(0x10000 + ((code - 0xD800) << 10) + (low_code - 0xDC00)))
                    i += 12
                    continue
            i += 6
            continue
        if 0xDC00 <= code <= 0xDFFF:
            i += 6
            continue
        out.append(chr(code))
        i += 6
    return "".join(out)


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
        "   dengan urutan kunci persis seperti di atas (thought, action, action_input, final_answer).\n"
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
        "atau data tidak ada di observasi, langsung `final_answer` dengan penolakan sopan dan jujur tanpa mengarang fakta.\n"
        "6. Konteks Multi-Turn: bila `conversation_history` tersedia, pahami rujukan konteks percakapan sebelumnya "
        "(seperti nama shelter, titik bahaya, atau jumlah pengungsi terakhir), namun tetap panggil alat MCP saat "
        "membutuhkan data terkini atau rujukan dokumen."
    )


def _normalize_chat_history(
    chat_history: Optional[Sequence[Dict[str, Any]]],
) -> List[Dict[str, str]]:
    """Keep clean text-only multi-turn user/assistant turns for prompt continuity."""
    normalized: List[Dict[str, str]] = []
    for item in chat_history or ():
        if not isinstance(item, dict):
            continue
        role = str(item.get("role", "")).strip()
        if role not in {"user", "assistant"}:
            continue
        if item.get("metadata"):
            continue
        raw_content = item.get("content", "")
        if isinstance(raw_content, list):
            text_parts = [
                str(part.get("text", "") if isinstance(part, dict) else part)
                for part in raw_content
            ]
            content = "\n".join(p for p in text_parts if p.strip()).strip()
        else:
            content = str(raw_content or "").strip()
        if content:
            normalized.append({"role": role, "content": content[:1200]})
    return normalized[-10:]
