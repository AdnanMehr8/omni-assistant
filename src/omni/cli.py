"""OMNI-ASSISTANT CLI (Typer).

Top-level command groups:
  - omni chat           one-shot chat (router + memory)
  - omni daemon         unified daemon (JSON-RPC + REST + WS)
  - omni worker         Celery worker
  - omni beat           Celery beat scheduler
  - omni jobs           continuous-work job CRUD
  - omni profile        hardware profile + recommended mode
  - omni status         provider status (rate + health + breaker)
  - omni memory         memory stats
  - omni scan           contract analysis
  - omni defi           IL / compare / TVL
  - omni crypto         exploits / token-safety / primitives
  - omni robot          parse / run / plan / fk / ik / ros-check / rdt-check
  - omni mcp            OMNI-as-MCP-Server (peer to OpenClaw)
  - omni openclaw       export openclaw.plugin.json descriptors

Run `omni --help` for the full tree, or `omni <group> --help` for any subgroup.
"""
from __future__ import annotations

import typer
from rich.console import Console

from omni.config import print_config_summary

console = Console()
app = typer.Typer(
    name="omni",
    help="OMNI-ASSISTANT v0.1 — multi-modal multi-provider AI assistant.",
    add_completion=False,
    rich_markup_mode="rich",
    invoke_without_command=True,
)


@app.callback()
def _root(
    ctx: typer.Context,
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Enable debug logging"),
    config: bool = typer.Option(False, "--config", help="Print resolved config and exit"),
) -> None:
    """OMNI-ASSISTANT global options."""
    if verbose:
        import logging
        logging.getLogger("omni").setLevel(logging.DEBUG)
    if config:
        print_config_summary(console)
        raise typer.Exit(0)
    # If user invoked `omni` with no command, show help and exit cleanly.
    if ctx.invoked_subcommand is None:
        console.print(ctx.get_help())
        raise typer.Exit(0)


# Subcommand group registrations — each is a Typer app defined in its own module
# and added below. Keep this section minimal; logic lives in the submodules.

# We register at module-import time. Each sub-app has no upstream deps on
# `app`, so the imports are safe and one-directional.

def _register() -> None:
    from omni.commands import chat, profile, status, memory, scan, defi, crypto, jobs, robot, mcp, openclaw, daemon
    from omni.commands import worker_beat
    app.add_typer(chat.app, name="chat",     help="One-shot chat via the router.")
    app.add_typer(daemon.app, name="daemon", help="Start the unified daemon (JSON-RPC + REST + WS).")
    app.add_typer(worker_beat.app, name="worker", help="Start a Celery worker.")
    app.add_typer(worker_beat.app, name="beat",   help="Start Celery beat (scheduler).")
    app.add_typer(profile.app, name="profile", help="Show hardware profile + recommended mode.")
    app.add_typer(status.app, name="status",   help="Show provider status (rate + health + breaker).")
    app.add_typer(memory.app, name="memory",   help="Memory store operations.")
    app.add_typer(scan.app, name="scan",       help="Static-analysis contract scanner.")
    app.add_typer(defi.app, name="defi",       help="DeFi analytics (IL, compare, TVL).")
    app.add_typer(crypto.app, name="crypto",   help="Crypto & security tooling.")
    app.add_typer(jobs.app, name="jobs",       help="Continuous-work job CRUD.")
    app.add_typer(robot.app, name="robot",     help="Robotics control center.")
    app.add_typer(mcp.app, name="mcp",         help="OMNI-as-MCP-Server (peer to OpenClaw).")
    app.add_typer(openclaw.app, name="openclaw", help="Export openclaw.plugin.json descriptors.")


_register()
