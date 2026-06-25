"""JobStore — SQLite-backed continuous-work job CRUD (spec §4.20).

Stores user-scheduled jobs (cron, interval, ETA) in a dedicated SQLite DB so
the daemon + worker can recover after restart. The Celery beat schedule is
populated from this table at startup.
"""
from __future__ import annotations

import json
import sqlite3
import threading
import uuid
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator


@dataclass
class Job:
    id: str
    name: str
    task: str
    cron: str | None
    interval_sec: int | None
    params: dict
    status: str        # "pending" | "running" | "success" | "failed" | "retry" | "canceled"
    last_run_ts: float | None
    last_result: str | None
    created_at: float

    def schedule_summary(self) -> str:
        if self.cron:
            return f"cron {self.cron!r}"
        if self.interval_sec:
            return f"every {self.interval_sec}s"
        return "once"


_SCHEMA = """
CREATE TABLE IF NOT EXISTS jobs (
    id          TEXT PRIMARY KEY,
    name        TEXT NOT NULL,
    task        TEXT NOT NULL,
    cron        TEXT,
    interval_s  INTEGER,
    params      TEXT NOT NULL DEFAULT '{}',
    status      TEXT NOT NULL DEFAULT 'pending',
    last_run_ts REAL,
    last_result TEXT,
    created_at  REAL NOT NULL
);
"""


class JobStore:
    def __init__(self, db_path: str | Path) -> None:
        # If we're passed the main omni.db, use a sibling jobs.db to keep tables isolated.
        p = Path(db_path)
        if p.name == "omni.db":
            p = p.with_name("omni_jobs.db")
        self.db_path = str(p)
        self._lock = threading.Lock()
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        c = sqlite3.connect(self.db_path, isolation_level=None, check_same_thread=False)
        c.row_factory = sqlite3.Row
        return c

    @contextmanager
    def _cur(self) -> Iterator[sqlite3.Cursor]:
        with self._lock:
            c = self._connect()
            try:
                yield c
            finally:
                c.close()

    def _init_schema(self) -> None:
        with self._cur() as c:
            c.executescript(_SCHEMA)

    # -- CRUD --------------------------------------------------------------

    def create(self, *, name: str, task: str,
               cron: str | None = None, interval: int | None = None,
               params: dict | None = None) -> Job:
        import time
        if bool(cron) == bool(interval):
            raise ValueError("exactly one of cron or interval must be set")
        jid = uuid.uuid4().hex[:12]
        with self._cur() as c:
            c.execute(
                "INSERT INTO jobs (id, name, task, cron, interval_s, params, status, created_at) "
                "VALUES (?,?,?,?,?,?, 'pending', ?)",
                (jid, name, task, cron, interval, json.dumps(params or {}), time.time()),
            )
        return self.get(jid)  # type: ignore[return-value]

    def get(self, job_id: str) -> Job | None:
        with self._cur() as c:
            r = c.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
            return self._row(r) if r else None

    def list(self) -> list[Job]:
        with self._cur() as c:
            rs = c.execute("SELECT * FROM jobs ORDER BY created_at DESC").fetchall()
            return [self._row(r) for r in rs if r]

    def cancel(self, job_id: str) -> bool:
        with self._cur() as c:
            c.execute("UPDATE jobs SET status = 'canceled' WHERE id = ?", (job_id,))
            return c.total_changes > 0

    def set_status(self, job_id: str, status: str, last_result: str | None = None) -> None:
        import time
        with self._cur() as c:
            c.execute(
                "UPDATE jobs SET status = ?, last_run_ts = ?, last_result = COALESCE(?, last_result) WHERE id = ?",
                (status, time.time(), last_result, job_id),
            )

    def _row(self, r) -> Job:
        try:
            params = json.loads(r["params"])
        except Exception:
            params = {}
        return Job(
            id=r["id"],
            name=r["name"],
            task=r["task"],
            cron=r["cron"],
            interval_sec=r["interval_s"],
            params=params,
            status=r["status"],
            last_run_ts=r["last_run_ts"],
            last_result=r["last_result"],
            created_at=r["created_at"],
        )
