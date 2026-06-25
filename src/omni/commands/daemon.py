"""`omni daemon` — start the unified daemon (JSON-RPC + REST + WS).

Subcommands:
  omni daemon                   bind default :8000 and run forever
  omni daemon --with-scheduler  also start Celery worker + beat in-process
  omni daemon status            is a daemon already running? on which host:port?
  omni daemon stop              find + kill the running daemon on this port
"""
from __future__ import annotations

import os
import signal
import subprocess
import sys
from typing import Optional

import typer
from rich.console import Console

app = typer.Typer(rich_markup_mode="rich", invoke_without_command=True)
console = Console()


def _port_from_settings() -> int:
    from omni.config import get_settings
    return int(get_settings().daemon.port)


def _listening_pid(port: int) -> Optional[int]:
    """Return the PID currently holding a LISTEN socket on `port`, or None.

    Uses `netstat -ano` (works on every Windows version + Linux + macOS).
    """
    try:
        out = subprocess.check_output(
            ["netstat", "-ano"], timeout=5, text=True, errors="replace",
        )
    except Exception as e:
        console.print(f"[red]netstat failed:[/red] {e}")
        return None
    needle = f":{port}"
    for line in out.splitlines():
        if needle not in line or "LISTENING" not in line and "LISTEN" not in line:
            continue
        # netstat output ends with the PID column on Windows.
        # On Linux "LISTEN" appears in the state column instead.
        parts = line.split()
        try:
            pid = int(parts[-1])
            if pid > 0:
                return pid
        except (ValueError, IndexError):
            continue
    return None


def _pid_is_omni(pid: int) -> bool:
    """Best-effort check: is this PID running `python -m omni daemon`?

    On Windows we use WMIC to fetch the actual command line (the `tasklist`
    columns we have access to without /V don't show it). On Linux/macOS we
    fall back to trusting netstat.
    """
    if os.name != "nt":
        return True
    try:
        out = subprocess.check_output(
            ["wmic", "process", "where", f"ProcessId={pid}",
             "get", "CommandLine", "/format:list"],
            timeout=5, text=True, errors="replace",
        )
    except Exception:
        # `wmic` was removed in Windows 11 24H2; fall back to tasklist.
        try:
            out = subprocess.check_output(
                ["powershell", "-NoProfile", "-Command",
                 f"(Get-CimInstance Win32_Process -Filter \"ProcessId={pid}\").CommandLine"],
                timeout=5, text=True, errors="replace",
            )
        except Exception:
            return False
    lower = out.lower()
    return "omni" in lower and ("daemon" in lower or "-m omni" in lower)


@app.callback(invoke_without_command=True)
def daemon_cmd(
    ctx: typer.Context,
    with_scheduler: bool = typer.Option(False, "--with-scheduler", help="Also start Celery worker + beat"),
    host: str = typer.Option(None, "--host", help="Bind host (overrides OMNI_HOST / .env)"),
    port: int = typer.Option(None, "--port", help="Bind port (overrides OMNI_PORT / .env)"),
) -> None:
    # If a subcommand was given, dispatch it and don't start the server.
    if ctx.invoked_subcommand is not None:
        return

    from omni.config import get_settings
    from omni.daemon.server import build_app

    s = get_settings()
    if host is not None:
        s.daemon.host = host
        os.environ["OMNI_HOST"] = host
    if port is not None:
        s.daemon.port = int(port)
        os.environ["OMNI_PORT"] = str(port)

    # Refuse to start if the port is already taken by another process.
    existing = _listening_pid(s.daemon.port)
    if existing and existing != os.getpid():
        console.print(
            f"[red]Port {s.daemon.port} is already in use by PID {existing}.[/red]\n"
            f"  Run [bold]omni daemon status[/bold] for details, or\n"
            f"  Run [bold]omni daemon stop[/bold] to terminate it, or\n"
            f"  Run [bold]omni daemon --port {s.daemon.port + 1}[/bold] to bind a different port."
        )
        raise typer.Exit(1)

    app_ = build_app(with_scheduler=with_scheduler)
    console.print(f"[green]OMNI daemon[/green] http://{s.daemon.host}:{s.daemon.port}  "
                  f"scheduler={with_scheduler}")
    import uvicorn
    uvicorn.run(app_, host=s.daemon.host, port=s.daemon.port, log_level=s.daemon.log_level.lower())


# -- subcommands --------------------------------------------------------------


@app.command("status")
def daemon_status(
    port: int = typer.Option(None, "--port", help="Port to check (default: OMNI_PORT / 8000)"),
) -> None:
    """Show whether a daemon is running, on which host:port, and its PID."""
    p = int(port) if port is not None else _port_from_settings()
    pid = _listening_pid(p)
    if pid is None:
        console.print(f"[yellow]No daemon listening on :{p}[/yellow]")
        raise typer.Exit(0)
    is_omni = _pid_is_omni(pid)
    tag = "[green]OMNI[/green]" if is_omni else "[red]non-OMNI[/red]"
    console.print(f"Daemon on :{p} → PID {pid} ({tag})")
    if not is_omni:
        console.print(f"  [dim]PID {pid} is not a python/omni process — be careful before killing.[/dim]")


@app.command("stop")
def daemon_stop(
    port: int = typer.Option(None, "--port", help="Port to stop the daemon on (default: OMNI_PORT / 8000)"),
    force: bool = typer.Option(False, "--force", "-f", help="Skip the OMNI-process sanity check"),
) -> None:
    """Terminate the running daemon on the configured port."""
    p = int(port) if port is not None else _port_from_settings()
    pid = _listening_pid(p)
    if pid is None:
        console.print(f"[yellow]No daemon listening on :{p}[/yellow]")
        raise typer.Exit(0)
    if not force and not _pid_is_omni(pid):
        console.print(
            f"[red]Refusing to kill PID {pid} on :{p}: it does not look like an OMNI process.[/red]\n"
            f"Re-run with --force to override."
        )
        raise typer.Exit(1)
    try:
        if os.name == "nt":
            subprocess.check_call(["taskkill", "/F", "/PID", str(pid)], timeout=10)
        else:
            os.kill(pid, signal.SIGTERM)
        console.print(f"[green]Killed daemon on :{p} (PID {pid})[/green]")
    except Exception as e:
        console.print(f"[red]Failed to kill PID {pid}:[/red] {e}")
        raise typer.Exit(1)
