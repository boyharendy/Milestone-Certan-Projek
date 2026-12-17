"""Async ReAct streaming, grounded citation builder, and HITL resume orchestration."""

from __future__ import annotations

import asyncio
from pathlib import Path
import time
from typing import Any, AsyncIterator, Callable, Dict, List, Optional, Sequence

from src.agent_core import AgentResponse, GeminiReActBrain, ReActAgent
from src.ui.components import (
    MCP_TOOL_METADATA,
    link_citations,
    render_agent_alert_html,
    render_dispatch_confirmation_html,
    render_grounding_and_citations_html,
    render_mcp_tool_status_html,
    render_reasoning_trace_html,
    unlink_citations,
)
from src.ui.labels import humanize_tool_name
from src.ui.mcp_manager import ChatStreamFrame, PersistentMCPManager, citation_choices, extract_rag_chunks

__all__ = [
    "ChatStreamFrame",
    "AgentChatService",
    "PersistentMCPManager",
    "OPERATOR_STOP_NOTICE",
    "agent_history",
    "classify_agent_error",
    "finalize_cancelled_history",
    "message_text",
]

_PLACEHOLDER_KEYS = {"", "your_api_key_here", "replace_with_your_key", "changeme"}
_TRANSIENT_PREFIXES = (
    "Memproses ",
    "Menyintesis hasil observasi",
    "Menghubungkan FastMCP",
    "Memverifikasi ulang sitasi",
)
STREAM_CURSOR = " ▌"
OPERATOR_STOP_NOTICE = (
    "Proses agen dihentikan oleh operator. Tidak ada perubahan baru yang dicatat ke basis data; "
    "silakan ubah atau kirim ulang perintah."
)


def message_text(msg: Any) -> str:
    """Return plain text of a chat message whose content may be a str or Gradio 6 content-part list."""
    raw = msg.get("content", "") if isinstance(msg, dict) else getattr(msg, "content", "")
    if isinstance(raw, list):
        parts = [str(p.get("text", "")) if isinstance(p, dict) else str(p) for p in raw]
        return "\n".join(part for part in parts if part)
    return str(raw or "")


def classify_agent_error(exc: BaseException) -> str:
    """Map an exception to a user-facing error kind: quota, disconnected, or generic error."""
    text = f"{type(exc).__name__} {exc}".lower()
    if any(tok in text for tok in ("429", "resource_exhausted", "quota", "rate limit", "ratelimit")):
        return "quota"
    if any(
        tok in text
        for tok in ("connect", "closedresource", "brokenresource", "broken pipe", "timeout", "unavailable", "503", "network", "mcperror", "endofstream")
    ):
        return "disconnected"
    return "error"


def agent_history(history: Sequence[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Chat history as the agent should read it: citation links restored to ``[Sumber: …]`` text."""
    out: List[Dict[str, Any]] = []
    for raw in history:
        msg = dict(raw)
        content = msg.get("content")
        if isinstance(content, str):
            msg["content"] = unlink_citations(content)
        elif isinstance(content, list):
            msg["content"] = [
                {**part, "text": unlink_citations(str(part.get("text", "")))} if isinstance(part, dict) and "text" in part else part
                for part in content
            ]
        out.append(msg)
    return out


def finalize_cancelled_history(history: Optional[Sequence[Any]]) -> List[Dict[str, Any]]:
    """Close pending trace cards and drop transient placeholders after the operator stops the agent."""
    out: List[Dict[str, Any]] = []
    for raw in history or ():
        msg = dict(raw) if isinstance(raw, dict) else {"role": getattr(raw, "role", "assistant"), "content": message_text(raw)}
        meta = msg.get("metadata")
        if isinstance(meta, dict):
            clean_meta = {k: v for k, v in meta.items() if v is not None}
            if clean_meta.get("status") == "pending":
                clean_meta["status"] = "done"
                clean_meta["title"] = "Jejak Penalaran Agen (dihentikan operator)"
            msg["metadata"] = clean_meta
        elif "metadata" in msg:
            msg.pop("metadata", None)
        out.append(msg)
    if out and out[-1].get("role") == "assistant" and not out[-1].get("metadata"):
        text = message_text(out[-1])
        if text.startswith(_TRANSIENT_PREFIXES):
            out.pop()
        elif text.endswith(STREAM_CURSOR):
            out[-1] = {"role": "assistant", "content": text[: -len(STREAM_CURSOR)]}
    out.append({"role": "assistant", "content": OPERATOR_STOP_NOTICE})
    return out


class AgentChatService:
    """Orchestrates multi-turn ReAct streaming, Human-in-the-Loop gates, and MCP warmup."""

    def __init__(self, db_path: Optional[Path], api_key_fn: Callable[[], str]):
        self.mcp_manager = PersistentMCPManager(db_path=db_path)
        self._api_key_fn = api_key_fn

    async def ensure_mcp_ready(self) -> bool:
        try:
            client = await self.mcp_manager.get_client()
            await client.list_tools()
            return True
        except Exception:
            await self.mcp_manager.reset()
            return False

    @staticmethod
    def build_chatbot_with_trace(
        history_messages: Sequence[Dict[str, Any]],
        user_message: str,
        steps: Sequence[Dict[str, Any]],
        assistant_text: str,
        thought_done: bool,
        elapsed_ms: float = 0.0,
    ) -> List[Dict[str, Any]]:
        out: List[Dict[str, Any]] = []
        for raw in history_messages:
            msg = dict(raw) if isinstance(raw, dict) else {"role": getattr(raw, "role", "assistant"), "content": getattr(raw, "content", "")}
            meta = msg.get("metadata")
            if isinstance(meta, dict):
                clean_meta = {k: v for k, v in meta.items() if not (k == "duration" and v is None)}
                msg["metadata"] = clean_meta
            elif "metadata" in msg and meta is None:
                msg.pop("metadata", None)
            out.append(msg)
        if user_message:
            out.append({"role": "user", "content": user_message})
        if steps:
            summary_lines = [
                f"• Langkah {st.get('step_number')} — {humanize_tool_name(str(st.get('action', '')))} "
                f"[{'Sukses' if st.get('ok') else 'Koreksi'}, {float(st.get('latency_ms', 0.0)):.0f} ms] — {st.get('thought', '')}"
                for st in steps
            ]
            trace_meta: Dict[str, Any] = {
                "title": "Jejak Penalaran Agen (ReAct + FastMCP)"
                if thought_done
                else "Agen Sedang Menalar & Memanggil Alat MCP...",
                "status": "done" if thought_done else "pending",
            }
            if thought_done and elapsed_ms > 0:
                trace_meta["duration"] = round(elapsed_ms / 1000.0, 2)
            out.append({"role": "assistant", "content": "\n".join(summary_lines), "metadata": trace_meta})
        if assistant_text:
            out.append({"role": "assistant", "content": assistant_text})
        return out

    async def _drive_agent_stream(
        self,
        *,
        base_history: List[Dict[str, Any]],
        user_message: str,
        agent: ReActAgent,
        coro_factory: Any,
        initial_steps: Optional[List[Dict[str, Any]]] = None,
        carry_chunks: Sequence[Dict[str, Any]] = (),
    ) -> AsyncIterator[ChatStreamFrame]:
        tool_states: Dict[str, str] = {name: "idle" for name, _ in MCP_TOOL_METADATA}
        tool_details: Dict[str, str] = {}
        steps: List[Dict[str, Any]] = list(initial_steps or ())
        queue: asyncio.Queue[Dict[str, Any]] = asyncio.Queue()
        llm_label = lambda: getattr(agent.brain, "model_used", "Gemini ReAct")  # noqa: E731

        def _mark_step(step: Dict[str, Any]) -> None:
            act = str(step.get("action", ""))
            if act not in tool_states:
                return
            err_code = str(((step.get("observation") or {}).get("error") or {}).get("code", ""))
            if err_code == "OPERATOR_CANCELLED":
                tool_states[act] = "cancelled"
                tool_details.pop(act, None)
                return
            tool_states[act] = "success" if step.get("ok") else "error"
            tool_details[act] = f"{float(step.get('latency_ms', 0.0) or 0.0):.0f} ms"

        for st in steps:
            _mark_step(st)

        async def _on_event(ev: Dict[str, Any]) -> None:
            await queue.put(ev)

        task = asyncio.create_task(coro_factory(_on_event))
        t_start = time.perf_counter()
        streamed_answer = ""
        last_stream_emit = 0.0

        def _live_frame(preview_steps: List[Dict[str, Any]], text: str, done: bool, label: str) -> ChatStreamFrame:
            rag_chunks = extract_rag_chunks(preview_steps)
            return ChatStreamFrame(
                chatbot_messages=self.build_chatbot_with_trace(
                    base_history, user_message, preview_steps, text, done,
                    (time.perf_counter() - t_start) * 1000.0 if done else 0.0,
                ),
                mcp_status_html=render_mcp_tool_status_html(
                    tool_states, mcp_connected=self.mcp_manager.connected, llm_label=llm_label(), tool_details=tool_details,
                ),
                reasoning_trace_html=render_reasoning_trace_html(preview_steps),
                citation_panel_html=render_grounding_and_citations_html({}, rag_chunks, 0),
                citation_choices=citation_choices(rag_chunks),
                rag_chunks=rag_chunks,
                pending_confirmation=None,
                confirmation_html="",
                grounding_dict={},
                status_label=label,
            )

        try:
            while True:
                if task.done() and queue.empty():
                    break
                try:
                    ev = await asyncio.wait_for(queue.get(), timeout=0.08)
                except asyncio.TimeoutError:
                    continue

                ev_type = ev.get("type")
                if ev_type == "tool_start":
                    streamed_answer = ""
                    action = str(ev.get("action", ""))
                    action_label = humanize_tool_name(action)
                    if action in tool_states:
                        tool_states[action] = "running"
                        tool_details[action] = "berjalan"
                    preview_steps = [
                        *steps,
                        {
                            "step_number": ev.get("step_number", len(steps) + 1),
                            "thought": ev.get("thought", ""),
                            "action": action,
                            "action_input": ev.get("action_input", {}),
                            "observation": {"status": f"Sedang menjalankan {action_label}..."},
                            "ok": True,
                            "self_correction": False,
                            "latency_ms": 0.0,
                        },
                    ]
                    yield _live_frame(preview_steps, f"Memproses {action_label}...", False, f"Menjalankan alat: {action_label}")
                elif ev_type == "step_completed":
                    step = dict(ev["step"])
                    steps.append(step)
                    _mark_step(step)
                    action_label = humanize_tool_name(str(step.get("action", "")))
                    yield _live_frame(
                        steps, "Menyintesis hasil observasi...", False,
                        f"Langkah {step.get('step_number')} selesai ({action_label})",
                    )
                elif ev_type == "answer_delta":
                    streamed_answer = str(ev.get("text") or "")
                    now = time.perf_counter()
                    if streamed_answer and now - last_stream_emit >= 0.04:
                        last_stream_emit = now
                        yield _live_frame(steps, streamed_answer + STREAM_CURSOR, True, "Mengalirkan token jawaban LLM...")
                elif ev_type == "grounding_retry":
                    streamed_answer = ""
                    yield _live_frame(
                        steps, "Memverifikasi ulang sitasi terhadap sumber dokumen...", False,
                        "Koreksi grounding: menyusun ulang jawaban",
                    )
        finally:
            if not task.done():
                task.cancel()

        resp: AgentResponse = await task
        resp_dict = resp.to_dict()
        final_steps = list(resp_dict.get("steps") or ())
        for st in final_steps:
            _mark_step(st)
        if resp.pending_confirmation:
            p_act = str(resp.pending_confirmation.get("action", ""))
            if p_act in tool_states:
                tool_states[p_act] = "awaiting_confirmation"
                tool_details.pop(p_act, None)

        grounding_dict = dict(resp_dict.get("grounding") or {})
        grounding_dict["tool_steps"] = len(final_steps)
        rag_chunks = extract_rag_chunks(final_steps)
        if not rag_chunks and carry_chunks and grounding_dict.get("valid_citations"):
            # Follow-up answered from sources verified in an earlier turn: keep them inspectable.
            rag_chunks = [dict(c) for c in carry_chunks]
            grounding_dict["carried_sources"] = True
        choices = citation_choices(rag_chunks)
        cite_html = render_grounding_and_citations_html(grounding_dict, rag_chunks, 0)
        trace_html = render_reasoning_trace_html(final_steps, pending_confirmation=resp.pending_confirmation)
        mcp_html = render_mcp_tool_status_html(
            tool_states, mcp_connected=self.mcp_manager.connected, llm_label=resp.model_used, tool_details=tool_details,
        )
        confirm_html = render_dispatch_confirmation_html(resp.pending_confirmation)
        elapsed_ms = (time.perf_counter() - t_start) * 1000.0
        answer_text = resp.final_answer or ""
        verified = resp.status == "completed" and bool(grounding_dict.get("is_grounded", True))
        verified_n = len(grounding_dict.get("valid_citations") or []) if verified else 0

        def _final_frame(text: str, done: bool, label: str, pending: Optional[Dict[str, Any]] = None) -> ChatStreamFrame:
            shown = link_citations(text, rag_chunks, verified_n) if done else text
            return ChatStreamFrame(
                chatbot_messages=self.build_chatbot_with_trace(
                    base_history, user_message, final_steps, shown, done, elapsed_ms
                ),
                mcp_status_html=mcp_html,
                reasoning_trace_html=trace_html,
                citation_panel_html=cite_html,
                citation_choices=choices,
                rag_chunks=rag_chunks,
                pending_confirmation=pending,
                confirmation_html=confirm_html if pending else "",
                grounding_dict=grounding_dict,
                status_label=label,
            )

        if resp.status == "awaiting_confirmation":
            yield _final_frame(answer_text, True, "Menunggu persetujuan Human-in-the-Loop", resp.pending_confirmation)
            return

        done_label = "Selesai · Terverifikasi" if verified else "Selesai · Perlu tinjauan operator"

        if streamed_answer:
            # Real LLM tokens were already streamed live; publish the grounding-verified final text once.
            yield _final_frame(answer_text, True, done_label)
            return

        # Fallback typing animation for brains without token streaming (offline/fake brains).
        words = answer_text.split(" ")
        chunk_size = max(2, min(5, (len(words) // 20) or 2))
        for end_idx in range(chunk_size, len(words) + chunk_size, chunk_size):
            partial = " ".join(words[:end_idx])
            is_final = end_idx >= len(words)
            yield _final_frame(partial, is_final, done_label if is_final else "Mengalirkan respons terverifikasi...")
            if not is_final:
                await asyncio.sleep(0.018)

    async def stream_chat(
        self,
        user_message: str,
        chat_history: Optional[Sequence[Dict[str, Any]]],
        *,
        require_confirmation: bool = True,
        max_steps: int = 8,
        ood_threshold: float = 0.50,
        prior_rag_chunks: Optional[Sequence[Dict[str, Any]]] = None,
    ) -> AsyncIterator[ChatStreamFrame]:
        base_history = [dict(m) for m in (chat_history or ())]
        cleaned_query = (user_message or "").strip()
        carry = [dict(c) for c in (prior_rag_chunks or ()) if isinstance(c, dict)] if base_history else []
        if not cleaned_query:
            yield ChatStreamFrame(
                chatbot_messages=base_history,
                mcp_status_html=render_mcp_tool_status_html(mcp_connected=self.mcp_manager.connected),
                reasoning_trace_html=render_reasoning_trace_html([]),
                citation_panel_html=render_grounding_and_citations_html({}, []),
                citation_choices=[],
                rag_chunks=[],
                pending_confirmation=None,
                confirmation_html="",
                grounding_dict={},
                status_label="Masukkan pertanyaan operasional terlebih dahulu.",
            )
            return

        api_key = self._api_key_fn()
        if api_key.lower() in _PLACEHOLDER_KEYS:
            notice = render_agent_alert_html("missing_key")
            yield ChatStreamFrame(
                chatbot_messages=self.build_chatbot_with_trace(base_history, cleaned_query, [], notice, True),
                mcp_status_html=render_mcp_tool_status_html(mcp_connected=self.mcp_manager.connected, llm_label="Menunggu GEMINI_API_KEY"),
                reasoning_trace_html=render_reasoning_trace_html([], status_note="Eksekusi LLM dilewati: GEMINI_API_KEY belum diset."),
                citation_panel_html=render_grounding_and_citations_html({}, []),
                citation_choices=[],
                rag_chunks=[],
                pending_confirmation=None,
                confirmation_html="",
                grounding_dict={},
                status_label="GEMINI_API_KEY belum diset",
                error_kind="missing_key",
                restore_input=cleaned_query,
            )
            return

        yield ChatStreamFrame(
            chatbot_messages=self.build_chatbot_with_trace(base_history, cleaned_query, [], "Menghubungkan FastMCP dan menyiapkan penalaran agen...", False),
            mcp_status_html=render_mcp_tool_status_html(mcp_connected=self.mcp_manager.connected),
            reasoning_trace_html=render_reasoning_trace_html([], status_note=f"Memulai kueri (τ OOD={ood_threshold:.2f}, batas langkah={max_steps})..."),
            citation_panel_html=render_grounding_and_citations_html({}, []),
            citation_choices=[],
            rag_chunks=[],
            pending_confirmation=None,
            confirmation_html="",
            grounding_dict={},
            status_label="Menghubungkan server MCP...",
        )

        try:
            brain = GeminiReActBrain(api_key=api_key)
            client = await self.mcp_manager.get_client()
            agent = ReActAgent(
                brain=brain,
                tool_client=client,
                max_steps=int(max_steps),
                ood_threshold=float(ood_threshold),
            )
            confirm_tuple = ("catat_penugasan_evakuasi",) if require_confirmation else ()
            async for frame in self._drive_agent_stream(
                base_history=base_history,
                user_message=cleaned_query,
                agent=agent,
                coro_factory=lambda cb: agent.run(
                    cleaned_query,
                    chat_history=agent_history(base_history),
                    on_event=cb,
                    confirm_actions=confirm_tuple,
                    prior_rag_chunks=carry,
                ),
                carry_chunks=carry,
            ):
                yield frame
        except Exception as exc:
            await self.mcp_manager.reset()
            kind = classify_agent_error(exc)
            err_msg = render_agent_alert_html(kind, f"{type(exc).__name__}: {exc}")
            labels = {
                "quota": "Kuota LLM habis · pertanyaan disimpan",
                "disconnected": "Layanan agen tidak terhubung · pertanyaan disimpan",
            }
            yield ChatStreamFrame(
                chatbot_messages=self.build_chatbot_with_trace(base_history, cleaned_query, [], err_msg, True),
                mcp_status_html=render_mcp_tool_status_html(mcp_connected=False, llm_label="Galat tertangani · koneksi disegarkan"),
                reasoning_trace_html=render_reasoning_trace_html([], status_note=f"Galat tertangani aman: {exc}"),
                citation_panel_html=render_grounding_and_citations_html({}, []),
                citation_choices=[],
                rag_chunks=[],
                pending_confirmation=None,
                confirmation_html="",
                grounding_dict={},
                status_label=labels.get(kind, "Kendala tertangani aman · pertanyaan disimpan"),
                error_kind=kind,
                restore_input=cleaned_query,
            )

    async def resolve_confirmation(
        self,
        pending_confirmation: Optional[Dict[str, Any]],
        approved: bool,
        chat_history: Optional[Sequence[Dict[str, Any]]],
        max_steps: int = 8,
    ) -> AsyncIterator[ChatStreamFrame]:
        base_history = [dict(m) for m in (chat_history or ())]
        while base_history and base_history[-1].get("role") == "assistant" and (
            base_history[-1].get("metadata")
            or message_text(base_history[-1]).startswith("Menunggu persetujuan operator")
        ):
            base_history.pop()
        if not pending_confirmation:
            yield ChatStreamFrame(
                chatbot_messages=base_history,
                mcp_status_html=render_mcp_tool_status_html(mcp_connected=self.mcp_manager.connected),
                reasoning_trace_html=render_reasoning_trace_html([]),
                citation_panel_html=render_grounding_and_citations_html({}, []),
                citation_choices=[],
                rag_chunks=[],
                pending_confirmation=None,
                confirmation_html="",
                grounding_dict={},
                status_label="Tidak ada aksi tertunda.",
            )
            return

        api_key = self._api_key_fn()
        try:
            brain = GeminiReActBrain(api_key=api_key)
            client = await self.mcp_manager.get_client()
            agent = ReActAgent(brain=brain, tool_client=client, max_steps=int(max_steps))
            async for frame in self._drive_agent_stream(
                base_history=base_history,
                user_message="",
                agent=agent,
                initial_steps=list(pending_confirmation.get("steps") or ()),
                coro_factory=lambda cb: agent.resume_confirmation(
                    pending_confirmation, approved=approved, on_event=cb
                ),
            ):
                yield frame
        except Exception as exc:
            await self.mcp_manager.reset()
            yield ChatStreamFrame(
                chatbot_messages=[*base_history, {"role": "assistant", "content": render_agent_alert_html(classify_agent_error(exc), f"Konfirmasi gagal dilanjutkan: {exc}")}],
                mcp_status_html=render_mcp_tool_status_html(mcp_connected=False),
                reasoning_trace_html=render_reasoning_trace_html([], status_note=str(exc)),
                citation_panel_html=render_grounding_and_citations_html({}, []),
                citation_choices=[],
                rag_chunks=[],
                pending_confirmation=None,
                confirmation_html="",
                grounding_dict={},
                status_label="Konfirmasi gagal",
                error_kind=classify_agent_error(exc),
            )
