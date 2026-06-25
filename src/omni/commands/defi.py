"""`omni defi` — DeFi analytics (IL, strategy compare, TVL)."""
from __future__ import annotations

import typer
from rich.console import Console
from rich.table import Table

app = typer.Typer(invoke_without_command=True)
console = Console()


@app.command("iloss")
def iloss_cmd(
    ratio: float = typer.Argument(..., help="Price ratio (e.g. 0.3 for 70% down, 1.5 for 50% up)"),
    numerical: bool = typer.Option(False, "--numerical", help="Print float instead of human-readable string"),
) -> None:
    from omni.tools.crypto.defi_analytics import iloss
    out = iloss(ratio, numerical=numerical)
    console.print(f"IL(ratio={ratio}) = [bold]{out}[/bold]")


@app.command("compare")
def compare_cmd(
    days: int = typer.Option(30, "--days", help="Number of days to simulate"),
    var_a: float = typer.Option(0.5, "--var-a", help="Token A volatility"),
    var_b: float = typer.Option(0.5, "--var-b", help="Token B volatility"),
    rw_a: float = typer.Option(0.0, "--rw-a", help="A reward share"),
    rw_b: float = typer.Option(0.0, "--rw-b", help="B reward share"),
    rw_ab: float = typer.Option(0.05, "--rw-ab", help="LP reward APR"),
    fees_ab: float = typer.Option(0.003, "--fees", help="LP fee APR"),
) -> None:
    from omni.tools.crypto.defi_analytics import compare
    out = compare(days, var_a, var_b, rw_a, rw_b, rw_ab, fees_ab)
    t = Table(title=f"Strategy Compare (days={days})", show_lines=False)
    t.add_column("Strategy"); t.add_column("Value")
    for k, v in out.items():
        t.add_row(k, f"{v:.4f}" if isinstance(v, (int, float)) else str(v))
    console.print(t)


@app.command("tvl")
def tvl_cmd(
    protocol: str = typer.Argument(..., help="Protocol name (e.g. aave)"),
) -> None:
    from omni.tools.crypto.tvl import decompose_tvl
    # Try DefiLlama live; fall back to cached sample.
    from omni.tools.crypto.defi_analytics import get_protocol
    data = get_protocol(protocol)
    if not data:
        console.print(f"[yellow]No live data for {protocol!r}; showing bucket schema with zeros.[/yellow]")
        data = {}
    out = decompose_tvl(data)
    t = Table(title=f"TVL buckets: {protocol}", show_lines=False)
    t.add_column("Bucket"); t.add_column("USD")
    for k, v in out.items():
        t.add_row(k, f"${v:,.0f}")
    console.print(t)
