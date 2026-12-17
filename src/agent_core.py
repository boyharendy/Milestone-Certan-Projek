"""ReAct agent orchestrator integrating Gemini API, ChromaDB RAG, and FastMCP tools."""

from __future__ import annotations

import argparse
import asyncio
import json
import os
from pathlib import Path
import time
from typing import Any, Callable, Dict, List, Optional, Sequence

from dotenv import load_dotenv
from google import genai
from google.genai import types

from src.bpbd_db import BPBDDatabase
from src.mcp_client import MCPToolClient
from src.react_loop import ReActAgent
from src.react_types import (
    AgentResponse,
    ReActStep,
    _FALLBACK_GEMINI_MODELS,
    _RETRYABLE_TOKENS,
    _RETRY_DELAY_RE,
    _build_system_prompt,
    _extract_json_object,
    _normalize_chat_history,
    extract_streaming_final_answer,
)

load_dotenv(override=True)

__all__ = [
    "AgentResponse",
    "GeminiReActBrain",
    "ReActAgent",
    "ReActStep",
    "_build_system_prompt",
    "_extract_json_object",
    "_normalize_chat_history",
    "main",
    "run_agent_query",
]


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
        self.configured_model = (model_name or os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")).strip()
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
                except Exception as exc:
                    last_error = exc
                    err_str = str(exc)
                    if any(tok in err_str for tok in _RETRYABLE_TOKENS):
                        if any(tok in err_str for tok in ("429", "503", "504", "RESOURCE_EXHAUSTED", "DEADLINE_EXCEEDED")):
                            saw_rate_or_server_err = True
                        continue
                    raise
                try:
                    decision = _extract_json_object(response.text or "")
                except ValueError as exc:
                    # Empty / MALFORMED_RESPONSE / truncated JSON is transient: retry on the next model or attempt.
                    last_error = RuntimeError(f"Respons model {model} tidak berupa JSON valid: {exc}")
                    saw_rate_or_server_err = True
                    continue
                self.model_used = model
                return decision
            if attempt < max_attempts - 1 and saw_rate_or_server_err and last_error is not None:
                match = _RETRY_DELAY_RE.search(str(last_error))
                default_delay = min(20.0, 4.0 * (attempt + 1))
                delay = min(20.0, max(2.0, float(match.group(1)) + 1.0)) if match else default_delay
                time.sleep(delay)
                continue
            break
        raise RuntimeError(f"Semua kandidat model Gemini gagal: {last_error}")

    def _stream_gemini_sync(
        self,
        system_prompt: str,
        user_payload: str,
        on_partial: Callable[[str], None],
    ) -> Dict[str, Any]:
        """Stream the JSON decision token-by-token, forwarding the growing `final_answer` text.

        Any streaming failure (rate limit, network, malformed JSON) falls back to the robust
        non-streaming path with model fallback and backoff; `on_partial("")` tells the UI to
        discard a partially shown draft.
        """
        buffer = ""
        emitted = ""
        try:
            stream = self.client.models.generate_content_stream(
                model=self.model_used,
                contents=user_payload,
                config=types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    temperature=self.temperature,
                    response_mime_type="application/json",
                ),
            )
            for chunk in stream:
                piece = getattr(chunk, "text", None) or ""
                if not piece:
                    continue
                buffer += piece
                partial = extract_streaming_final_answer(buffer)
                if partial and len(partial) > len(emitted):
                    emitted = partial
                    on_partial(partial)
            return _extract_json_object(buffer)
        except Exception:
            if emitted:
                on_partial("")
            return self._call_gemini_sync(system_prompt, user_payload)

    async def next_decision(
        self,
        user_query: str,
        tools: List[Dict[str, Any]],
        history: List[Dict[str, Any]],
        conversation_history: Optional[Sequence[Dict[str, Any]]] = None,
        on_answer_delta: Optional[Callable[[str], None]] = None,
    ) -> Dict[str, Any]:
        system_prompt = _build_system_prompt(tools)
        payload_dict: Dict[str, Any] = {
            "user_query": user_query,
            "history": history,
            "instruction": "Tentukan langkah berikutnya (tool call atau final_answer) dalam JSON valid.",
        }
        if conversation_history:
            payload_dict["conversation_history"] = list(conversation_history)[-10:]
        prompt_payload = json.dumps(payload_dict, ensure_ascii=False)
        if on_answer_delta is None:
            return await asyncio.to_thread(self._call_gemini_sync, system_prompt, prompt_payload)

        loop = asyncio.get_running_loop()

        def _forward(text: str) -> None:
            loop.call_soon_threadsafe(on_answer_delta, text)

        return await asyncio.to_thread(self._stream_gemini_sync, system_prompt, prompt_payload, _forward)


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
