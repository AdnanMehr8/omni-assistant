"""`omni jobs` — continuous-work job CRUD (Celery-backed)."""
from __future__ import annotations

import typer
from rich.console import Console
from rich.table import Table

app = typer.Typer(invoke_without_command=True)
console = Console()


@app.command("list")
def list_cmd() -> None:
    from omni.work.jobs import JobStore
    from omni.config import get_settings
    s = get_settings()
    store = JobStore(s.storage.db_path)
    rows = store.list()
    t = Table(title=f"Jobs ({len(rows)})", show_lines=False)
    t.add_column("ID"); t.add_column("Name"); t.add_column("Schedule"); t.add_column("Status")
    for j in rows:
        t.add_row(j.id, j.name, j.schedule_summary(), j.status)
    console.print(t)


@app.command("create")
def create_cmd(
    name:    str   = typer.Option(..., "--name", help="Job name"),
    task:    str   = typer.Option(..., "--task", help="Task name (e.g. omni.work.tasks.debug_task)"),
    cron:    str   = typer.Option(None, "--cron", help='Cron expression, e.g. "*/5 * * * *"'),
    interval: int  = typer.Option(None, "--interval", help="Interval seconds (mutually exclusive with --cron)"),
    params:  str   = typer.Option("{}", "--params", help="JSON params string"),
) -> None:
    if bool(cron) == bool(interval):
        raise typer.BadParameter("provide exactly one of --cron or --interval")
    import json
    from omni.work.jobs import JobStore
    from omni.config import get_settings
    s = get_settings()
    store = JobStore(s.storage.db_path)
    job = store.create(
        name=name, task=task,
        cron=cron, interval=interval,
        params=json.loads(params),
    )
    console.print(f"[green]Created job[/green] id={job.id} name={job.name} status={job.status}")


@app.command("cancel")
def cancel_cmd(job_id: str = typer.Argument(..., help="Job ID")) -> None:
    from omni.work.jobs import JobStore
    from omni.config import get_settings
    s = get_settings()
    store = JobStore(s.storage.db_path)
    ok = store.cancel(job_id)
    console.print("OK" if ok else f"job {job_id} not found")
