"""`omni chat` — one-shot chat via the router + memory.

Usage:
  omni chat "explain reentrancy"
  omni chat "hello" --verbose   # show routing decision trace
"""
from __future__ import annotations

import typer
from rich.console import Console
from rich.panel import Panel

app = typer.Typer(invoke_without_command=True)
console = Console()


@app.callback(invoke_without_command=True)
def chat_cmd(
    ctx: typer.Context,
    message: str = typer.Argument(..., help="User message to send through the router."),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Show routing decision trace"),
) -> None:
    if not message:
        raise typer.BadParameter("message must be a non-empty string")
    # Lazy import to keep the CLI snappy and the import graph clean.
    from omni.router.router import ModelRouter
    from omni.router.catalog import ProviderRegistry
    from omni.ratelimit.manager import RateLimitManager
    from omni.memory.store import ContinuousLearning

    registry = ProviderRegistry.load()
    rate_mgr = RateLimitManager(registry)
    router = ModelRouter(registry, rate_mgr)
    memory = ContinuousLearning()

    provider = router.route_request(task_complexity="low", modality="text", urgency="normal")
    messages = [{"role": "user", "content": message}]
    response = provider.complete(messages)

    console.print(Panel(response.text, title=f"[{provider.name}]", border_style="cyan"))
    if verbose:
        console.print(f"[dim]routing: {response.routing_decision}[/dim]")

    # Learn from this interaction (positive feedback = default for chat CLI)
    obs = memory.learn_from_interaction(
        query=message,
        response=response.text,
        provider_used=provider.name,
        user_feedback="none",
    )
    obs_id = obs.content_hash if obs else None
    console.print(f"[dim]tokens: in={response.tokens_in} out={response.tokens_out} "
                  f"latency={response.latency_ms}ms message_id={obs_id}[/dim]")
