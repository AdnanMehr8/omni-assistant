"""`omni status` — show provider status (rate-limit availability, health, breaker)."""
from __future__ import annotations

import typer
from rich.console import Console
from rich.table import Table

app = typer.Typer(rich_markup_mode="rich", invoke_without_command=True)
console = Console()


@app.callback(invoke_without_command=True)
def status_cmd() -> None:
    from omni.router.catalog import ProviderRegistry
    from omni.ratelimit.manager import RateLimitManager
    from omni.ratelimit.circuit_breaker import CircuitBreaker
    import os

    registry = ProviderRegistry.load()
    rm = RateLimitManager(registry)

    t = Table(title="Provider Status", show_lines=False)
    t.add_column("Provider"); t.add_column("Rate/min"); t.add_column("Available")
    t.add_column("Health"); t.add_column("Breaker"); t.add_column("Mode"); t.add_column("API key")
    for meta in registry.all():
        cb = CircuitBreaker(name=meta.key)
        b = rm.bucket(meta.key)
        avail = b.available() if b else 0.0
        # Inspect the actual env var so users can see *which* key (or lack thereof)
        # is responsible for the configured/unconfigured verdict — much more
        # actionable than just "[--] unconfigured".
        if meta.key == "mock":
            health = "[OK] healthy"
            mode = "always-on"
            key_disp = "[dim]n/a[/dim]"
        elif meta.env_key is None:
            health = "[OK] healthy"
            mode = "always-on"
            key_disp = "[dim]n/a[/dim]"
        else:
            v = os.environ.get(meta.env_key, "").strip()
            if not v:
                health = "[--] unconfigured"
                mode = "needs key"
                key_disp = f"[red]{meta.env_key}= (empty)[/red]"
            else:
                # Mask the key for display: first 4 chars + "…" + last 4 chars.
                head = v[:4]
                tail = v[-4:] if len(v) > 8 else ""
                key_disp = f"[green]{meta.env_key}={head}…{tail}[/green]" if tail else f"[green]{meta.env_key}={head}[/green]"
                health = "[OK] healthy"
                mode = "live"
        t.add_row(
            meta.display_name,
            str(meta.rate_per_min),
            f"{avail:.1f}",
            health,
            cb.state,
            mode,
            key_disp,
        )
    console.print(t)
