"""OmniMcpServer — stdio + HTTP transports for the MCP protocol.

Uses the official `mcp` Python SDK. If unavailable, falls back to a hand-rolled
stdio JSON-RPC loop (covers the subset OpenClaw uses).
"""
from __future__ import annotations

import json
import logging
import sys
from typing import Any

from omni.mcp.errors import INTERNAL_ERROR, INVALID_PARAMS, METHOD_NOT_FOUND, McpError
from omni.mcp.tools import TOOLS, TOOL_BY_NAME

log = logging.getLogger("omni.mcp")


class OmniMcpServer:
    """MCP server exposing OMNI tools. Stdio transport by default."""

    def __init__(self) -> None:
        self._initialized = False
        self._peer = "unknown"

    # -- public transports -------------------------------------------------

    def run_stdio(self) -> None:
        """JSON-RPC over stdin/stdout. Implements the MCP `initialize` + `tools/*` methods."""
        log.info("OMNI MCP stdio: ready")
        for raw in sys.stdin:
            raw = raw.strip()
            if not raw:
                continue
            try:
                msg = json.loads(raw)
            except Exception:
                self._err(None, -32700, "parse error")
                continue
            self._handle(msg)

    def run_http(self, host: str = "127.0.0.1", port: int = 8001) -> None:
        """Streamable-HTTP transport (minimal). Requires the `mcp` SDK."""
        try:
            from mcp.server.fastmcp import FastMCP  # type: ignore
        except Exception as e:
            log.error("HTTP transport requires `mcp` SDK: %s", e)
            return
        app = FastMCP("omni")
        # Register each OMNI tool as an MCP tool.
        for t in TOOLS:
            schema = t.input_schema
            desc = t.description
            handler = t.handler
            # Use FastMCP's add_tool via decorator trick (synchronous only — FastMCP tool
            # body returns a string; we JSON-serialize the handler's dict result).
            def _make(h, s):
                def _fn(**kwargs) -> str:
                    return json.dumps(h(kwargs), default=str)
                _fn.__annotations__ = {k: Any for k in s.get("properties", {}).keys()}
                return _fn
            try:
                app.add_tool(_make(handler, schema), name=t.name, description=desc)
            except Exception as e:
                log.warning("failed to register %s over HTTP: %s", t.name, e)
        app.run(transport="streamable-http", host=host, port=port)

    # -- internal handlers -------------------------------------------------

    def _handle(self, msg: dict) -> None:
        method = msg.get("method", "")
        rid = msg.get("id")
        params = msg.get("params") or {}
        try:
            if method == "initialize":
                self._peer = params.get("clientInfo", {}).get("name", "unknown")
                self._initialized = True
                self._ok(rid, {
                    "protocolVersion": "2024-11-05",
                    "serverInfo": {"name": "omni", "version": "0.1.0"},
                    "capabilities": {"tools": {}},
                })
            elif method == "tools/list":
                self._ok(rid, {"tools": [t.manifest() for t in TOOLS]})
            elif method == "tools/call":
                self._call_tool(rid, params)
            elif method == "ping":
                self._ok(rid, {})
            elif method == "notifications/initialized":
                return
            else:
                self._err(rid, METHOD_NOT_FOUND, f"method not found: {method}")
        except McpError as e:
            self._err(rid, e.code, e.message)
        except Exception as e:
            self._err(rid, INTERNAL_ERROR, str(e))

    def _call_tool(self, rid, params: dict) -> None:
        name = params.get("name", "")
        args = params.get("arguments") or {}
        tool = TOOL_BY_NAME.get(name)
        if tool is None:
            self._err(rid, METHOD_NOT_FOUND, f"tool not found: {name}")
            return
        try:
            result = tool.handler(args)
        except Exception as e:
            self._err(rid, INTERNAL_ERROR, f"tool {name} failed: {e}")
            return
        # MCP content envelope: a list of {"type": "text", "text": "..."} content.
        self._ok(rid, {
            "content": [{"type": "text", "text": json.dumps(result, default=str)}],
            "isError": False,
        })

    def _ok(self, rid, result: Any) -> None:
        out = {"jsonrpc": "2.0", "id": rid, "result": result}
        sys.stdout.write(json.dumps(out) + "\n")
        sys.stdout.flush()

    def _err(self, rid, code: int, message: str) -> None:
        out = {"jsonrpc": "2.0", "id": rid, "error": {"code": code, "message": message}}
        sys.stdout.write(json.dumps(out) + "\n")
        sys.stdout.flush()
