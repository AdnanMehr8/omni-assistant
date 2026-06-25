"""`omni mcp` — OMNI-as-MCP-Server (peer to OpenClaw).

  omni mcp serve                  # stdio (default transport)
  omni mcp serve --http :8001     # streamable HTTP transport
"""
from __future__ import annotations

import typer
from rich.console import Console

app = typer.Typer(invoke_without_command=True)
console = Console()


@app.command("serve")
def serve_cmd(
    http: str = typer.Option("", "--http", help="Bind host:port for HTTP transport (e.g. :8001)"),
) -> None:
    from omni.mcp.server import OmniMcpServer
    srv = OmniMcpServer()
    if http:
        host, _, port = http.partition(":")
        port = int(port or "8001")
        console.print(f"[cyan]OMNI MCP server[/cyan] listening on http://{host}:{port}")
        srv.run_http(host=host, port=port)
    else:
        console.print("[cyan]OMNI MCP server[/cyan] stdio (press Ctrl-C to stop)", markup=False)
        srv.run_stdio()
