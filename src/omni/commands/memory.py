"""`omni memory` — memory store operations.

Usage:
  omni memory stats
"""
from __future__ import annotations

import typer
from rich.console import Console
from rich.table import Table

app = typer.Typer(invoke_without_command=True)
console = Console()


@app.command("stats")
def stats_cmd() -> None:
    from omni.memory.store import ContinuousLearning
    from omni.config import get_settings
    s = get_settings()
    cl = ContinuousLearning(db_path=s.storage.db_path, chroma_path=None)
    info = cl.stats()
    t = Table(title="Memory Store Stats", show_lines=False)
    t.add_column("Metric"); t.add_column("Value")
    for k, v in info.items():
        t.add_row(k, str(v))
    console.print(t)
