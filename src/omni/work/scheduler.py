"""Beat schedule loader — syncs JobStore rows into Celery's beat_schedule."""
from __future__ import annotations

from datetime import timedelta

from celery.schedules import crontab

from omni.work.celery_app import app
from omni.work.jobs import JobStore


def sync_jobs_into_beat(jobs_db_path) -> int:
    """Load active jobs from the JobStore and add them to Celery's beat schedule.

    Returns the number of jobs synced.
    """
    store = JobStore(jobs_db_path)
    jobs = [j for j in store.list() if j.status not in ("canceled",)]
    for j in jobs:
        if j.cron:
            expr = j.cron.split()
            sched = crontab(*expr)
        elif j.interval_sec:
            sched = timedelta(seconds=int(j.interval_sec))
        else:
            continue
        app.conf.beat_schedule[f"job-{j.id}"] = {
            "task": j.task,
            "schedule": sched,
            "args": [],
            "kwargs": j.params,
        }
    return len(jobs)
