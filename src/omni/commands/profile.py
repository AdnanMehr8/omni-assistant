"""`omni profile` — print hardware profile + recommended deployment mode.

Pass `--verbose` to also see which GPU/network detector fired and the raw
values each produced.
"""
from __future__ import annotations

import typer
from rich.console import Console
from rich.table import Table

app = typer.Typer(invoke_without_command=True)
console = Console()


@app.callback(invoke_without_command=True)
def profile_cmd(
    verbose: bool = typer.Option(False, "--verbose", "-v",
                                  help="Show per-detector raw output."),
) -> None:
    from omni.hardware.profiler import HardwareProfiler
    hw = HardwareProfiler(verbose=verbose)
    p = hw.to_dict()
    mode = hw.select_deployment_mode()

    t = Table(title="Hardware Profile", show_lines=False)
    t.add_column("Metric"); t.add_column("Value")
    rows = [
        ("CPU cores", str(p["cpu_cores"])),
        ("RAM (GB)", f"{p['ram_gb']:.2f}"),
        ("GPU available", str(p["has_gpu"])),
        ("GPU name", p.get("gpu_name", "—")),
        ("GPU VRAM (GB)", f"{p['gpu_vram']:.2f}"),
        ("Network (Mbps)", f"{p['network_mbps']:.1f}"),
    ]
    for k, v in rows:
        t.add_row(k, v)
    console.print(t)
    console.print(f"\n[bold green]Recommended deployment mode:[/bold green] {mode}")
    if p.get("gpu_detector"):
        console.print(f"[dim](GPU detected via {p['gpu_detector']})[/dim]")
