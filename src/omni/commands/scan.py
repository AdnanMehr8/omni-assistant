"""`omni scan` — static-analysis contract scanner.

Usage:
  omni scan --sol path/to/Contract.sol
"""
from __future__ import annotations

from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

app = typer.Typer(invoke_without_command=True)
console = Console()


@app.callback(invoke_without_command=True)
def scan_cmd(
    sol: Path = typer.Option(..., "--sol", help="Path to a Solidity source file"),
) -> None:
    from omni.tools.crypto.contract_analyzer import analyze_contract
    if not sol.exists():
        raise typer.BadParameter(f"file not found: {sol}")
    src = sol.read_text(encoding="utf-8", errors="ignore")
    report = analyze_contract(src)
    t = Table(title=f"Contract Analysis: {sol.name} (risk={report['risk_score']})", show_lines=False)
    t.add_column("#"); t.add_column("Rule"); t.add_column("Severity"); t.add_column("Line"); t.add_column("Description")
    for i, f in enumerate(report["findings"], 1):
        t.add_row(str(i), f["rule"], f["severity"], str(f.get("line", "—")), f["description"])
    console.print(t)
    console.print(f"\n[dim]{report['summary']}[/dim]")
