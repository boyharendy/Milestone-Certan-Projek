"""Warm persistent FastMCP stdio client lifecycle and stream frame helpers."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

from src.mcp_client import MCPToolClient
from src.ui.labels import format_citation_tag


@dataclass(frozen=True)
class ChatStreamFrame:
    """Single streamed UI snapshot emitted while ReAct executes or types final response."""

    chatbot_messages: List[Dict[str, Any]]
    mcp_status_html: str
    reasoning_trace_html: str
    citation_panel_html: str
    citation_choices: List[str]
    rag_chunks: List[Dict[str, Any]]
    pending_confirmation: Optional[Dict[str, Any]]
    confirmation_html: str
    grounding_dict: Dict[str, Any]
    status_label: str
    error_kind: str = ""  # "", "disconnected", "quota", "missing_key" or "error"
    restore_input: str = ""  # unprocessed question handed back to the composer after a failure


def extract_rag_chunks(steps: Sequence[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Collect deduplicated RAG chunks across tool step observations."""
    chunks: List[Dict[str, Any]] = []
    seen = set()
    for step in steps:
        if step.get("action") != "cari_dokumen_sop":
            continue
        obs = step.get("observation") or {}
        if not obs.get("ok"):
            continue
        for item in (obs.get("data") or {}).get("results") or []:
            key = (item.get("source_file"), item.get("page_number"), item.get("chunk_id"))
            if key not in seen:
                seen.add(key)
                chunks.append(dict(item))
    return chunks


def citation_choices(chunks: Sequence[Dict[str, Any]]) -> List[str]:
    """Build interactive dropdown labels for retrieved RAG chunks."""
    return [
        f"[{i}] {format_citation_tag(str(c.get('source_file', '')), int(c.get('page_number', 0) or 0))} · Relevansi {float(c.get('similarity_score', 0.0)) * 100:.0f}%"
        for i, c in enumerate(chunks, start=1)
    ]


class PersistentMCPManager:
    """Keeps one warm MCP stdio subprocess per running asyncio loop to eliminate cold-start lag.

    The stdio client context is entered *and* exited inside a single dedicated owner task, because
    anyio cancel scopes must be closed by the task that opened them. Gradio runs every event in its
    own task, so closing the client from a request task would raise
    ``RuntimeError: Attempted to exit cancel scope in a different task``.
    """

    def __init__(self, db_path: Optional[Path] = None):
        self.db_path = db_path
        self._client: Optional[MCPToolClient] = None
        self._loop: Optional[asyncio.AbstractEventLoop] = None
        self._lock: Optional[asyncio.Lock] = None
        self._owner_task: Optional[asyncio.Task] = None
        self._stop_event: Optional[asyncio.Event] = None
        self.connected: bool = False

    def _get_lock(self) -> asyncio.Lock:
        loop = asyncio.get_running_loop()
        if self._lock is None or self._loop is not loop:
            self._lock = asyncio.Lock()
        return self._lock

    async def _own_client(self, ready: "asyncio.Future[MCPToolClient]", stop: asyncio.Event) -> None:
        try:
            async with MCPToolClient(db_path=self.db_path) as client:
                if not ready.done():
                    ready.set_result(client)
                await stop.wait()
        except BaseException as exc:  # noqa: BLE001 - surface startup failures to the awaiting caller
            if not ready.done():
                ready.set_exception(exc if isinstance(exc, Exception) else RuntimeError(str(exc)))
            if isinstance(exc, asyncio.CancelledError):
                return
        finally:
            self.connected = False

    def _is_alive(self, loop: asyncio.AbstractEventLoop) -> bool:
        return (
            self._client is not None
            and self._loop is loop
            and self._client._session is not None
            and self._owner_task is not None
            and not self._owner_task.done()
        )

    async def get_client(self) -> MCPToolClient:
        loop = asyncio.get_running_loop()
        async with self._get_lock():
            if self._is_alive(loop):
                self.connected = True
                return self._client  # type: ignore[return-value]
            await self.reset()
            ready: "asyncio.Future[MCPToolClient]" = loop.create_future()
            stop = asyncio.Event()
            task = loop.create_task(self._own_client(ready, stop), name="bpbd-mcp-owner")
            try:
                client = await ready
            except BaseException:
                stop.set()
                await asyncio.gather(task, return_exceptions=True)
                raise
            self._owner_task = task
            self._stop_event = stop
            self._client = client
            self._loop = loop
            self.connected = True
            return client

    async def reset(self) -> None:
        task, stop = self._owner_task, self._stop_event
        self._owner_task = None
        self._stop_event = None
        self._client = None
        self.connected = False
        if task is None or stop is None:
            return
        stop.set()
        try:
            if task.get_loop() is asyncio.get_running_loop():
                await asyncio.wait_for(asyncio.shield(task), timeout=5.0)
        except Exception:  # best-effort shutdown of a stale subprocess
            if not task.done():
                task.cancel()
