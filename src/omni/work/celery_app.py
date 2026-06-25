"""Celery app factory.

Broker + backend default to `redis://127.0.0.1:6379/0` / `/1`. If Redis is
unavailable, the app still constructs (Celery's eager mode lets you call
tasks synchronously for tests; production jobs just won't enqueue).
"""
from __future__ import annotations

from celery import Celery

from omni.config import get_settings


def build_celery() -> Celery:
    s = get_settings()
    app = Celery(
        "omni",
        broker=s.redis.broker_url,
        backend=s.redis.result_backend,
        include=[
            "omni.work.tasks",
        ],
    )
    app.conf.update(
        task_serializer="json",
        accept_content=["json"],
        result_serializer="json",
        timezone="UTC",
        enable_utc=True,
        task_track_started=True,
        task_acks_late=True,
        worker_prefetch_multiplier=1,
    )
    # Attach the user-defined beat schedule from config/jobs.yaml.
    if s.jobs_schedule:
        app.conf.beat_schedule = {
            name: {
                "task": spec["task"],
                "schedule": _schedule(spec.get("schedule", {})),
                "args": spec.get("args", []),
                "kwargs": spec.get("kwargs", {}),
            } for name, spec in s.jobs_schedule.items()
        }
    return app


def _schedule(spec: dict):
    """Convert a YAML schedule spec to a Celery schedule object."""
    t = (spec.get("type") or "interval").lower()
    if t == "cron":
        from celery.schedules import crontab
        expr = spec.get("expr", "0 0 * * *")
        parts = expr.split()
        return crontab(*parts)
    if t == "interval":
        from datetime import timedelta
        return timedelta(seconds=int(spec.get("every_sec", 60)))
    return int(spec.get("every_sec", 60))


# Module-level singleton for the Celery worker / beat entry points.
app = build_celery()
