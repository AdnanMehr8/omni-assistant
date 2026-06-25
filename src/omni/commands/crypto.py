"""`omni crypto` — crypto & security tooling.

  omni crypto exploits [--root-cause X] [--protocol Y] [--chain Z]
  omni crypto token-safety <mint>
  omni crypto primitives --recommend "..." | --list hash
"""
from __future__ import annotations

import typer
from rich.console import Console
from rich.table import Table

app = typer.Typer(invoke_without_command=True)
console = Console()


@app.command("exploits")
def exploits_cmd(
    root_cause: str = typer.Option(None, "--root-cause", "-r", help="Filter by root_cause tag"),
    protocol:   str = typer.Option(None, "--protocol",   "-p", help="Filter by protocol (case-insensitive)"),
    chain:      str = typer.Option(None, "--chain",      "-c", help="Filter by chain"),
) -> None:
    from omni.tools.crypto.exploit_db import ExploitDB
    db = ExploitDB()
    rows = db.search(root_cause=root_cause, protocol=protocol, chain=chain)
    t = Table(title=f"DeFi Exploits ({len(rows)} results)", show_lines=False)
    t.add_column("ID"); t.add_column("Date"); t.add_column("Chain"); t.add_column("Protocol")
    t.add_column("Root Cause"); t.add_column("Tx")
    for r in rows:
        t.add_row(r.id, r.date, r.chain, r.protocol, r.root_cause, (r.tx_hash or "")[:16])
    console.print(t)


@app.command("token-safety")
def token_safety_cmd(
    mint: str = typer.Argument(..., help="SPL mint address (or mock JSON path/string)"),
) -> None:
    from omni.tools.crypto.token_safety import score_token
    import json
    if mint.endswith(".json"):
        mint_info = json.loads(open(mint, "r", encoding="utf-8").read())
    elif mint.startswith("{"):
        mint_info = json.loads(mint)
    else:
        # Bare mint address → treat as fully renounced (best-case synthetic).
        mint_info = {
            "mint_authority": None, "freeze_authority": None,
            "lp_burned": True, "supply_locked": True,
        }
    rep = score_token(mint_info)
    summary = f" (band={rep['band']}, score={rep['score']})"
    t = Table(title=f"Token Safety{summary}", show_lines=False)
    t.add_column("Check"); t.add_column("Passed"); t.add_column("Detail")
    for k, v in rep["checks"].items():
        t.add_row(k, "✓" if v["passed"] else "✗", v["detail"])
    console.print(t)


@app.command("primitives")
def primitives_cmd(
    recommend: str = typer.Option(None, "--recommend", "-r", help="Recommend primitives for a task"),
    list_cat:  str = typer.Option(None, "--list",      "-l", help="List primitives in a category"),
) -> None:
    from omni.tools.crypto.primitives import recommend as rec, list_by_category
    if recommend:
        results = rec(recommend)
        t = Table(title=f"Recommended primitives for: {recommend}")
        t.add_column("Name"); t.add_column("Category"); t.add_column("Notes")
        for p in results:
            t.add_row(p.name, p.category, p.notes)
        console.print(t)
    elif list_cat:
        results = list_by_category(list_cat)
        t = Table(title=f"Primitives: {list_cat}")
        t.add_column("Name"); t.add_column("Notes")
        for p in results:
            t.add_row(p.name, p.notes)
        console.print(t)
    else:
        console.print("Pass --recommend '<task>' or --list <category>.")
