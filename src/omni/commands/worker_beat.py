"""`omni worker` and `omni beat` — Celery entry points (standalone).

  omni worker        # start a Celery worker process
  omni beat          # start Celery beat (scheduler)
"""
from __future__ import annotations

import typer
from rich.console import Console

app = typer.Typer(invoke_without_command=True)
console = Console()


@app.command("worker")
def worker_cmd(
    concurrency: int = typer.Option(2, "--concurrency", "-c", help="Worker concurrency"),
    loglevel:    str = typer.Option("INFO", "--loglevel"),
) -> None:
    from omni.work.celery_app import app as celery_app
    argv = ["worker", f"--loglevel={loglevel}", f"--concurrency={concurrency}"]
    console.print(f"[cyan]Celery worker[/cyan] concurrency={concurrency}")
    celery_app.worker_main(argv)


@app.command("beat")
def beat_cmd(
    loglevel: str = typer.Option("INFO", "--loglevel"),
) -> None:
    from omni.work.celery_app import app as celery_app
    argv = ["beat", f"--loglevel={loglevel}"]
    console.print(f"[cyan]Celery beat[/cyan] (scheduler)")
    celery_app.worker_main(argv)
