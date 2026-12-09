"""Async MCP stdio client and protocol abstraction for BPBD tools."""

from __future__ import annotations

from contextlib import AsyncExitStack
import json
import os
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Protocol

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = Path(__file__).resolve().parent.parent


class ToolClientProtocol(Protocol):
    """Protocol implemented by both live MCPToolClient and offline test stubs."""

    async def list_tools(self) -> List[Dict[str, Any]]: ...

    async def call_tool(self, name: str, arguments: Dict[str, Any]) -> Dict[str, Any]: ...


def _parse_tool_result(call_result: Any) -> Dict[str, Any]:
    """Extract JSON payload from MCP CallToolResult content safely."""
    texts: List[str] = []
    for item in getattr(call_result, "content", []) or []:
        text = getattr(item, "text", None)
        if isinstance(text, str) and text.strip():
            texts.append(text.strip())

    raw_text = "\n".join(texts).strip()
    if not raw_text:
        return {
            "ok": False,
            "error": {
                "code": "EMPTY_MCP_RESPONSE",
                "message": "Server MCP tidak mengembalikan konten teks.",
                "suggestion": "Periksa parameter input dan coba panggil ulang alat.",
            },
        }
    try:
        parsed = json.loads(raw_text)
        if isinstance(parsed, dict):
            return parsed
        return {"ok": True, "data": parsed}
    except json.JSONDecodeError:
        is_error = bool(getattr(call_result, "isError", False))
        if is_error:
            return {
                "ok": False,
                "error": {
                    "code": "MCP_TOOL_ERROR",
                    "message": raw_text,
                    "suggestion": "Periksa format tipe argumen JSON dan ulangi pemanggilan alat.",
                },
            }
        return {"ok": True, "data": {"raw_text": raw_text}}


class MCPToolClient:
    """Client that connects to src.mcp_server over standard MCP stdio transport."""

    def __init__(
        self,
        db_path: Optional[Path | str] = None,
        python_executable: Optional[str] = None,
    ):
        self.db_path = str(Path(db_path).resolve()) if db_path is not None else None
        self.python_executable = python_executable or sys.executable
        self._stack: Optional[AsyncExitStack] = None
        self._session: Optional[ClientSession] = None

    async def __aenter__(self) -> "MCPToolClient":
        stack = AsyncExitStack()
        read_stream, write_stream = await stack.enter_async_context(stdio_client(self._server_params()))
        session = await stack.enter_async_context(ClientSession(read_stream, write_stream))
        await session.initialize()
        self._stack = stack
        self._session = session
        return self

    async def __aexit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        if self._stack is not None:
            await self._stack.aclose()
        self._stack = None
        self._session = None

    def _server_params(self) -> StdioServerParameters:
        env = os.environ.copy()
        env["PYTHONUTF8"] = "1"
        if self.db_path is not None:
            env["BPBD_DB_PATH"] = self.db_path
        return StdioServerParameters(
            command=self.python_executable,
            args=["-m", "src.mcp_server"],
            cwd=str(ROOT),
            env=env,
        )

    @staticmethod
    def _extract_tools(response: Any) -> List[Dict[str, Any]]:
        return [
            {
                "name": tool.name,
                "description": tool.description or "",
                "input_schema": getattr(tool, "input_schema", None) or {},
            }
            for tool in response.tools
        ]

    async def list_tools(self) -> List[Dict[str, Any]]:
        """Discover advertised tools and JSON schemas from the FastMCP server."""
        if self._session is not None:
            return self._extract_tools(await self._session.list_tools())
        async with self as connected:
            assert connected._session is not None
            return self._extract_tools(await connected._session.list_tools())

    async def call_tool(self, name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Invoke an MCP tool over JSON-RPC stdio and parse its structured response."""
        try:
            if self._session is not None:
                result = await self._session.call_tool(name, arguments or {})
                return _parse_tool_result(result)
            async with self as connected:
                assert connected._session is not None
                result = await connected._session.call_tool(name, arguments or {})
                return _parse_tool_result(result)
        except Exception as exc:
            return {
                "ok": False,
                "error": {
                    "code": "MCP_TRANSPORT_OR_SCHEMA_ERROR",
                    "message": f"Gagal memanggil alat '{name}': {exc}",
                    "suggestion": "Pastikan nama alat dan skema argumen sesuai dengan daftar tools MCP.",
                },
            }
