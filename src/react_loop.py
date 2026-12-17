"""Autonomous ReAct execution loop with streaming events and Human-in-the-Loop gating."""

from __future__ import annotations

import asyncio
import inspect
import json
import time
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

from src.grounding import SAFE_OOD_REFUSAL_TEMPLATE, carried_sources_observation, verify_grounding
from src.mcp_client import ToolClientProtocol
from src.react_types import AgentResponse, ReActStep, _normalize_chat_history


async def _emit_event(
    on_event: Optional[Callable[[Dict[str, Any]], Any]],
    event: Dict[str, Any],
) -> None:
    if on_event is None:
        return
    maybe = on_event(event)
    if inspect.isawaitable(maybe):
        await maybe


class ReActAgent:
    """Autonomous Thought -> Action -> Observation orchestrator with loop guards and grounding."""

    def __init__(
        self,
        brain: Any,
        tool_client: ToolClientProtocol,
        max_steps: int = 8,
        ood_threshold: Optional[float] = None,
    ):
        self.brain = brain
        self.tool_client = tool_client
        self.max_steps = max(2, int(max_steps))
        self.ood_threshold = ood_threshold
        self._carried_observations: List[Dict[str, Any]] = []

    def _grounding_context(self, observations: Sequence[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Observations of this run plus sources verified in earlier conversation turns."""
        return [*self._carried_observations, *observations]

    async def _ask_brain(
        self,
        query: str,
        tools: List[Dict[str, Any]],
        history: List[Dict[str, Any]],
        conversation_history: Sequence[Dict[str, str]],
        on_event: Optional[Callable[[Dict[str, Any]], Any]] = None,
    ) -> Dict[str, Any]:
        """Pass conversation_history / token-stream callbacks only to brains that declare support."""
        sig = inspect.signature(self.brain.next_decision)
        kwargs: Dict[str, Any] = {}
        if "conversation_history" in sig.parameters:
            kwargs["conversation_history"] = list(conversation_history)
        if on_event is not None and "on_answer_delta" in sig.parameters:

            def _on_answer_delta(text: str) -> None:
                maybe = on_event({"type": "answer_delta", "text": text})
                if inspect.isawaitable(maybe):
                    asyncio.ensure_future(maybe)

            kwargs["on_answer_delta"] = _on_answer_delta
        return await self.brain.next_decision(query, tools, history, **kwargs)

    async def _execute_tool(self, action: str, action_input: Dict[str, Any]) -> Tuple[Dict[str, Any], float]:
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
        except Exception as exc:
            obs = {
                "ok": False,
                "error": {
                    "code": "TOOL_EXECUTION_ERROR",
                    "message": f"Kesalahan saat menjalankan alat '{action}': {exc}",
                    "suggestion": "Periksa input alat atau status server MCP.",
                },
            }
        return obs, (time.perf_counter() - step_start) * 1000.0

    def _finalize_response(
        self,
        query: str,
        status: str,
        final_answer_text: str,
        steps: List[ReActStep],
        observations: List[Dict[str, Any]],
        self_correction_count: int,
        t0: float,
        pending_confirmation: Optional[Dict[str, Any]] = None,
    ) -> AgentResponse:
        if not final_answer_text and status != "awaiting_confirmation":
            report_check = verify_grounding("", self._grounding_context(observations))
            if report_check.has_rag_rejected_only:
                final_answer_text = SAFE_OOD_REFUSAL_TEMPLATE
                status = "completed"
            elif observations:
                lines = ["Batas langkah penalaran tercapai sebelum jawaban final tersusun. Ringkasan observasi alat:"]
                for obs in observations[-6:]:
                    tool = str(obs.get("tool_name", "-"))
                    if obs.get("ok"):
                        lines.append(f"- `{tool}`: berhasil dijalankan.")
                    else:
                        err = obs.get("error") or {}
                        lines.append(f"- `{tool}`: {err.get('message') or err.get('code') or 'galat tidak diketahui'}")
                lines.append("Silakan tinjau Jejak Penalaran Agen dan ajukan perintah lanjutan yang lebih spesifik.")
                final_answer_text = "\n".join(lines)
            else:
                final_answer_text = "Agen tidak menghasilkan langkah alat apa pun."

        final_report = verify_grounding(final_answer_text, self._grounding_context(observations))
        if status != "awaiting_confirmation" and final_report.has_rag_rejected_only:
            final_answer_text = SAFE_OOD_REFUSAL_TEMPLATE
            final_report = verify_grounding(final_answer_text, self._grounding_context(observations))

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
            pending_confirmation=pending_confirmation,
        )

    async def _run_loop(
        self,
        *,
        query: str,
        tools: List[Dict[str, Any]],
        steps: List[ReActStep],
        observations: List[Dict[str, Any]],
        history: List[Dict[str, Any]],
        seen_signatures: set[str],
        prev_step_failed: bool,
        self_correction_count: int,
        grounding_corrected_once: bool,
        conversation_history: List[Dict[str, str]],
        confirm_actions: set[str],
        on_event: Optional[Callable[[Dict[str, Any]], Any]],
        t0: float,
    ) -> AgentResponse:
        known_tool_names = {t["name"] for t in tools}
        final_answer_text = ""
        status = "max_steps_reached"
        pending_confirmation: Optional[Dict[str, Any]] = None

        remaining_budget = max(1, self.max_steps - len(steps))
        llm_failed = False
        for _ in range(remaining_budget):
            try:
                decision = await self._ask_brain(query, tools, history, conversation_history, on_event)
            except Exception as exc:
                if not observations:
                    raise
                # Keep the work already done by MCP tools instead of discarding the whole run.
                llm_failed = True
                history.append({"type": "llm_error", "message": str(exc)[:300]})
                await _emit_event(on_event, {"type": "llm_error", "message": str(exc)[:300]})
                break
            thought = str(decision.get("thought", "")).strip()
            action = str(decision.get("action", "")).strip()
            action_input = decision.get("action_input")
            if not isinstance(action_input, dict):
                action_input = {}

            if action == "final_answer":
                candidate = str(decision.get("final_answer") or thought).strip()
                report = verify_grounding(candidate, self._grounding_context(observations))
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
                await _emit_event(on_event, {"type": "grounding_retry", "thought": thought, "issues": list(report.issues)})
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
                step = ReActStep(len(steps) + 1, thought, action, action_input, obs, False, prev_step_failed, 0.0)
                if prev_step_failed:
                    self_correction_count += 1
                prev_step_failed = True
                steps.append(step)
                history.append(step.to_dict())
                await _emit_event(on_event, {"type": "step_completed", "step": step.to_dict()})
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
                await _emit_event(on_event, {"type": "loop_guard", "action": action})
                break

            if action in confirm_actions:
                pending_confirmation = {
                    "query": query,
                    "thought": thought,
                    "action": action,
                    "action_input": action_input,
                    "call_sig": call_sig,
                    "steps": [s.to_dict() for s in steps],
                    "observations": list(observations),
                    "history": list(history),
                    "seen_signatures": sorted(seen_signatures),
                    "prev_step_failed": prev_step_failed,
                    "self_correction_count": self_correction_count,
                    "grounding_corrected_once": grounding_corrected_once,
                    "conversation_history": list(conversation_history),
                    "confirm_actions": sorted(confirm_actions),
                    "carried_observations": list(self._carried_observations),
                }
                status = "awaiting_confirmation"
                final_answer_text = (
                    f"Menunggu persetujuan operator sebelum menjalankan `{action}` "
                    "untuk menulis perubahan ke basis data operasional BPBD."
                )
                await _emit_event(on_event, {"type": "awaiting_confirmation", "pending_confirmation": pending_confirmation})
                break

            seen_signatures.add(call_sig)
            await _emit_event(
                on_event,
                {"type": "tool_start", "step_number": len(steps) + 1, "thought": thought, "action": action, "action_input": action_input},
            )
            call_args = (
                {**action_input, "threshold": float(self.ood_threshold)}
                if action == "cari_dokumen_sop" and self.ood_threshold is not None and "threshold" not in action_input
                else action_input
            )
            obs, step_latency = await self._execute_tool(action, call_args)
            step_ok = bool(obs.get("ok", False))
            is_self_correction = prev_step_failed
            if is_self_correction:
                self_correction_count += 1

            step = ReActStep(len(steps) + 1, thought, action, action_input, obs, step_ok, is_self_correction, step_latency)
            steps.append(step)
            observations.append({"tool_name": action, **obs})
            history.append(step.to_dict())
            prev_step_failed = not step_ok
            await _emit_event(on_event, {"type": "step_completed", "step": step.to_dict()})

        if status == "max_steps_reached" and not final_answer_text and observations and not llm_failed:
            history.append(
                {
                    "type": "budget_exhausted",
                    "instruction": (
                        "Batas langkah alat tercapai. WAJIB keluarkan action=final_answer sekarang tanpa memanggil alat: "
                        "rangkum hasil observasi yang berhasil, sebutkan kendala/galat yang belum teratasi, dan berikan "
                        "rekomendasi tindakan bagi operator. Gunakan sitasi hanya dari observasi yang ada."
                    ),
                }
            )
            try:
                closing = await self._ask_brain(query, tools, history, conversation_history, on_event)
                if str(closing.get("action", "")).strip() == "final_answer":
                    candidate = str(closing.get("final_answer") or closing.get("thought") or "").strip()
                    if candidate:
                        final_answer_text = candidate
                        status = "completed"
            except Exception:
                pass

        resp = self._finalize_response(
            query=query,
            status=status,
            final_answer_text=final_answer_text,
            steps=steps,
            observations=observations,
            self_correction_count=self_correction_count,
            t0=t0,
            pending_confirmation=pending_confirmation,
        )
        if status != "awaiting_confirmation":
            await _emit_event(on_event, {"type": "completed", "response": resp.to_dict()})
        return resp

    async def run(
        self,
        query: str,
        chat_history: Optional[Sequence[Dict[str, Any]]] = None,
        on_event: Optional[Callable[[Dict[str, Any]], Any]] = None,
        confirm_actions: Sequence[str] = (),
        prior_rag_chunks: Sequence[Dict[str, Any]] = (),
    ) -> AgentResponse:
        """Run one ReAct turn; `prior_rag_chunks` are sources verified in earlier turns (multi-turn grounding)."""
        t0 = time.perf_counter()
        carried = carried_sources_observation(prior_rag_chunks)
        self._carried_observations = [carried] if carried else []
        tools = await self.tool_client.list_tools()
        conversation_history = _normalize_chat_history(chat_history)
        return await self._run_loop(
            query=query,
            tools=tools,
            steps=[],
            observations=[],
            history=[],
            seen_signatures=set(),
            prev_step_failed=False,
            self_correction_count=0,
            grounding_corrected_once=False,
            conversation_history=conversation_history,
            confirm_actions={str(a).strip() for a in confirm_actions if str(a).strip()},
            on_event=on_event,
            t0=t0,
        )

    async def resume_confirmation(
        self,
        pending_confirmation: Dict[str, Any],
        approved: bool,
        on_event: Optional[Callable[[Dict[str, Any]], Any]] = None,
    ) -> AgentResponse:
        """Execute or cancel a Human-in-the-Loop pending tool call and resume ReAct loop."""
        t0 = time.perf_counter()
        tools = await self.tool_client.list_tools()
        action = str(pending_confirmation["action"])
        action_input = dict(pending_confirmation.get("action_input") or {})
        thought = str(pending_confirmation.get("thought", ""))
        steps = [ReActStep(**s) for s in pending_confirmation.get("steps") or ()]
        observations = list(pending_confirmation.get("observations") or ())
        history = list(pending_confirmation.get("history") or ())
        seen_signatures = set(pending_confirmation.get("seen_signatures") or ())
        seen_signatures.add(str(pending_confirmation.get("call_sig") or f"{action}:{json.dumps(action_input, sort_keys=True)}"))
        prev_step_failed = bool(pending_confirmation.get("prev_step_failed", False))
        self_correction_count = int(pending_confirmation.get("self_correction_count", 0))
        grounding_corrected_once = bool(pending_confirmation.get("grounding_corrected_once", False))
        conversation_history = list(pending_confirmation.get("conversation_history") or ())
        confirm_actions = set(pending_confirmation.get("confirm_actions") or ()) - {action}
        self._carried_observations = list(pending_confirmation.get("carried_observations") or ())

        await _emit_event(
            on_event,
            {"type": "tool_start", "step_number": len(steps) + 1, "thought": thought, "action": action, "action_input": action_input},
        )
        if approved:
            call_args = (
                {**action_input, "threshold": float(self.ood_threshold)}
                if action == "cari_dokumen_sop" and self.ood_threshold is not None and "threshold" not in action_input
                else action_input
            )
            obs, step_latency = await self._execute_tool(action, call_args)
        else:
            obs = {
                "ok": False,
                "error": {
                    "code": "OPERATOR_CANCELLED",
                    "message": "Operator manusia menolak konfirmasi eksekusi penugasan ke basis data.",
                    "suggestion": "Sampaikan kepada operator bahwa penugasan dibatalkan tanpa mengubah database.",
                },
            }
            step_latency = 0.0

        step_ok = bool(obs.get("ok", False))
        step = ReActStep(len(steps) + 1, thought, action, action_input, obs, step_ok, prev_step_failed if False else False, step_latency)
        steps.append(step)
        observations.append({"tool_name": action, **obs})
        history.append(step.to_dict())
        await _emit_event(on_event, {"type": "step_completed", "step": step.to_dict()})

        return await self._run_loop(
            query=str(pending_confirmation.get("query", "")),
            tools=tools,
            steps=steps,
            observations=observations,
            history=history,
            seen_signatures=seen_signatures,
            prev_step_failed=not step_ok,
            self_correction_count=self_correction_count,
            grounding_corrected_once=grounding_corrected_once,
            conversation_history=conversation_history,
            confirm_actions=confirm_actions,
            on_event=on_event,
            t0=t0,
        )
