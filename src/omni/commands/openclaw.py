"""`omni openclaw` — export plugin descriptors for OpenClaw compatibility.

  omni openclaw export --out dist/openclaw-plugin
"""
from __future__ import annotations

from pathlib import Path

import typer
from rich.console import Console

app = typer.Typer(invoke_without_command=True)
console = Console()


@app.command("export")
def export_cmd(
    out: Path = typer.Option(Path("dist/openclaw-plugin"), "--out", help="Output directory"),
) -> None:
    from omni.openclaw_bridge.export import export_descriptors
    written = export_descriptors(out)
    for f in written:
        console.print(f"[green]wrote[/green] {f}")
