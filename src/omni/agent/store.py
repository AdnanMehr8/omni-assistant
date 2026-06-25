"""SQLite tables for the agent runtime (approvals, threads, messages, rules).

Reuses the same `omni.db` file as the memory store. All tables here are
created idempotently on first import.
"""
from __future__ import annotations

import json
import sqlite3
import threading
import time
import uuid
from contextlib import contextmanager
from dataclasses import dataclass, asdict, field
from pathlib import Path
from typing import Any, Iterator


SCHEMA = """
CREATE TABLE IF NOT EXISTS agent_approvals (
    id          TEXT PRIMARY KEY,
    kind        TEXT NOT NULL,        -- 'exec' | 'patch' | 'mcp' | 'permissions'
    payload     TEXT NOT NULL,        -- JSON
    decision    TEXT NOT NULL DEFAULT 'pending',  -- 'pending' | 'allow' | 'deny'
    decided_by  TEXT,
    reason      TEXT,
    created_at  REAL NOT NULL,
    decided_at  REAL
);
CREATE INDEX IF NOT EXISTS ix_agent_approvals_kind ON agent_approvals(kind);
CREATE INDEX IF NOT EXISTS ix_agent_approvals_decision ON agent_approvals(decision);

CREATE TABLE IF NOT EXISTS agent_rules (
    id          TEXT PRIMARY KEY,
    kind        TEXT NOT NULL,
    pattern     TEXT NOT NULL,        -- glob, regex, or arbitrary match key
    decision    TEXT NOT NULL,        -- 'allow' | 'deny'
    scope       TEXT NOT NULL DEFAULT 'workspace',  -- 'workspace' | 'global'
    created_at  REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_agent_rules_pattern ON agent_rules(pattern);

CREATE TABLE IF NOT EXISTS agent_threads (
    id          TEXT PRIMARY KEY,
    name        TEXT NOT NULL,
    cwd         TEXT NOT NULL,
    mode        TEXT NOT NULL DEFAULT 'default',
    model       TEXT,
    created_at  REAL NOT NULL,
    updated_at  REAL NOT NULL,
    archived    INTEGER NOT NULL DEFAULT 0,
    parent_id   TEXT
);
CREATE INDEX IF NOT EXISTS ix_agent_threads_updated ON agent_threads(updated_at DESC);
CREATE INDEX IF NOT EXISTS ix_agent_threads_archived ON agent_threads(archived);

CREATE TABLE IF NOT EXISTS agent_messages (
    id           TEXT PRIMARY KEY,
    thread_id    TEXT NOT NULL,
    role         TEXT NOT NULL,       -- 'user' | 'assistant' | 'system' | 'tool'
    content      TEXT NOT NULL,
    tool_name    TEXT,
    tool_payload TEXT,                -- JSON for tool calls / results
    provider     TEXT,
    tokens_in    INTEGER,
    tokens_out   INTEGER,
    ts           REAL NOT NULL,
    FOREIGN KEY (thread_id) REFERENCES agent_threads(id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS ix_agent_messages_thread ON agent_messages(thread_id, ts);

CREATE TABLE IF NOT EXISTS agent_execs (
    pid          INTEGER PRIMARY KEY,  -- process pid (we own it)
    thread_id    TEXT,
    command      TEXT NOT NULL,
    cwd          TEXT NOT NULL,
    started_at   REAL NOT NULL,
    ended_at     REAL,
    exit_code    INTEGER,
    approval_id  TEXT,
    status       TEXT NOT NULL DEFAULT 'running'  -- 'running' | 'done' | 'killed'
);
CREATE INDEX IF NOT EXISTS ix_agent_execs_thread ON agent_execs(thread_id);
"""


def _connect(db_path: str | Path) -> sqlite3.Connection:
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(db_path, isolation_level=None, check_same_thread=False)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA journal_mode=WAL")
    c.execute("PRAGMA synchronous=NORMAL")
    c.execute("PRAGMA foreign_keys=ON")
    return c


class AgentStore:
    """Thread-safe SQLite wrapper for the agent tables."""

    def __init__(self, db_path: str | Path) -> None:
        self.db_path = str(db_path)
        self._lock = threading.Lock()
        self._init_schema()
        self._seed_default_threads()

    @contextmanager
    def _cur(self) -> Iterator[sqlite3.Connection]:
        with self._lock:
            c = _connect(self.db_path)
            try:
                yield c
            finally:
                c.close()

    def _init_schema(self) -> None:
        with self._cur() as c:
            c.executescript(SCHEMA)

    def _seed_default_threads(self) -> None:
        """Insert a few example threads the first time the daemon boots."""
        with self._cur() as c:
            existing = c.execute("SELECT COUNT(*) n FROM agent_threads").fetchone()["n"]
            if existing > 0:
                return
            now = time.time()
            for name, mode, cwd in [
                ("Crypto research", "default", "."),
                ("Robotics sim", "plan", "."),
                ("Code review", "pair_programming", "."),
            ]:
                c.execute(
                    "INSERT INTO agent_threads(id, name, cwd, mode, created_at, updated_at, archived) "
                    "VALUES (?,?,?,?,?,?,0)",
                    (uuid.uuid4().hex[:12], name, cwd, mode, now, now),
                )


# ----- Models ----------------------------------------------------------------

@dataclass
class Approval:
    id: str
    kind: str
    payload: dict
    decision: str = "pending"
    decided_by: str | None = None
    reason: str | None = None
    created_at: float = field(default_factory=time.time)
    decided_at: float | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "kind": self.kind,
            "payload": self.payload,
            "decision": self.decision,
            "decided_by": self.decided_by,
            "reason": self.reason,
            "created_at": self.created_at,
            "decided_at": self.decided_at,
        }


@dataclass
class Thread:
    id: str
    name: str
    cwd: str
    mode: str = "default"
    model: str | None = None
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)
    archived: bool = False
    parent_id: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class AgentMessage:
    id: str
    thread_id: str
    role: str
    content: str
    tool_name: str | None = None
    tool_payload: dict | None = None
    provider: str | None = None
    tokens_in: int | None = None
    tokens_out: int | None = None
    ts: float = field(default_factory=time.time)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "thread_id": self.thread_id,
            "role": self.role,
            "content": self.content,
            "tool_name": self.tool_name,
            "tool_payload": self.tool_payload,
            "provider": self.provider,
            "tokens_in": self.tokens_in,
            "tokens_out": self.tokens_out,
            "ts": self.ts,
        }


# Module-level singleton getter, mirroring ContinuousLearning in omni.memory.store.
_singleton: AgentStore | None = None
_singleton_lock = threading.Lock()


def get_agent_store(db_path: str | Path | None = None) -> AgentStore:
    global _singleton
    with _singleton_lock:
        if _singleton is None:
            from omni.config import get_settings
            path = db_path or get_settings().storage.db_path
            _singleton = AgentStore(path)
        return _singleton


def reset_for_tests() -> None:
    """Test helper — drop the singleton so a new db_path takes effect."""
    global _singleton
    with _singleton_lock:
        _singleton = None
