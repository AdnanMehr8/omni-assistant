"""SQLite + FTS5 observation store (claude-mem dual-write pattern).

Every interaction is written to:
  1. `observations` (relational table; primary key on content_hash for dedup)
  2. `observations_fts` (FTS5 virtual table for lexical search)

ChromaDB is written by `omni.memory.store.ContinuousLearning` in parallel.
This module is intentionally SQLite-only (no chromadb dep) so it can run
in any environment — the dual-write happens in the ContinuousLearning wrapper.
"""
from __future__ import annotations

import json
import sqlite3
import threading
import time
from contextlib import contextmanager
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Iterable, Iterator


@dataclass
class Observation:
    content_hash: str
    content: str
    metadata_json: str
    embedding: str         # JSON-serialized list[float] (for caching; primary store is ChromaDB)
    feedback: str          # "positive" | "negative" | "none"
    provider: str
    created_at: float

    def metadata(self) -> dict:
        try:
            return json.loads(self.metadata_json)
        except Exception:
            return {}

    def to_dict(self) -> dict:
        return asdict(self)


_SCHEMA = """
CREATE TABLE IF NOT EXISTS observations (
    content_hash  TEXT PRIMARY KEY,
    content       TEXT NOT NULL,
    metadata_json TEXT NOT NULL DEFAULT '{}',
    embedding     TEXT NOT NULL DEFAULT '[]',
    feedback      TEXT NOT NULL DEFAULT 'none',
    provider      TEXT NOT NULL DEFAULT 'mock',
    created_at    REAL NOT NULL
);
CREATE VIRTUAL TABLE IF NOT EXISTS observations_fts USING fts5(
    content, content_hash UNINDEXED, tokenize='porter unicode61'
);
"""


class SqliteStore:
    """Thread-safe SQLite+FTS5 store. Pass `:memory:` for tests."""

    def __init__(self, db_path: str | Path) -> None:
        self.db_path = str(db_path)
        self._lock = threading.Lock()
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        c = sqlite3.connect(self.db_path, isolation_level=None, check_same_thread=False)
        c.row_factory = sqlite3.Row
        c.execute("PRAGMA journal_mode=WAL")
        c.execute("PRAGMA synchronous=NORMAL")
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

    def upsert(self, obs: Observation) -> None:
        with self._cur() as c:
            c.execute(
                "INSERT OR REPLACE INTO observations "
                "(content_hash, content, metadata_json, embedding, feedback, provider, created_at) "
                "VALUES (?,?,?,?,?,?,?)",
                (obs.content_hash, obs.content, obs.metadata_json, obs.embedding,
                 obs.feedback, obs.provider, obs.created_at),
            )
            c.execute("INSERT OR REPLACE INTO observations_fts(content, content_hash) VALUES (?,?)",
                      (obs.content, obs.content_hash))

    def get(self, content_hash: str) -> Observation | None:
        with self._cur() as c:
            r = c.execute("SELECT * FROM observations WHERE content_hash = ?", (content_hash,)).fetchone()
            return self._row(r) if r else None

    def list_recent(self, limit: int = 20) -> list[Observation]:
        with self._cur() as c:
            rs = c.execute("SELECT * FROM observations ORDER BY created_at DESC LIMIT ?", (limit,)).fetchall()
            return [self._row(r) for r in rs if r]

    def search_fts(self, query: str, limit: int = 10) -> list[Observation]:
        if not query.strip():
            return []
        with self._cur() as c:
            # Use FTS5's built-in ranking; safe to pass user input (parameterized).
            rs = c.execute(
                "SELECT o.* FROM observations_fts f "
                "JOIN observations o ON o.content_hash = f.content_hash "
                "WHERE observations_fts MATCH ? ORDER BY rank LIMIT ?",
                (query, limit),
            ).fetchall()
            return [self._row(r) for r in rs if r]

    def update_feedback(self, content_hash: str, feedback: str) -> bool:
        if feedback not in ("positive", "negative", "none"):
            return False
        with self._cur() as c:
            c.execute("UPDATE observations SET feedback = ? WHERE content_hash = ?",
                      (feedback, content_hash))
            return c.total_changes > 0

    def evict_low_value(self, limit: int = 10) -> list[str]:
        """Return content_hashes evicted (oldest + 'none' feedback)."""
        with self._cur() as c:
            rs = c.execute(
                "SELECT content_hash FROM observations WHERE feedback = 'none' "
                "ORDER BY created_at ASC LIMIT ?", (limit,),
            ).fetchall()
            hashes = [r["content_hash"] for r in rs]
            for h in hashes:
                c.execute("DELETE FROM observations WHERE content_hash = ?", (h,))
                c.execute("DELETE FROM observations_fts WHERE content_hash = ?", (h,))
            return hashes

    def stats(self) -> dict:
        with self._cur() as c:
            total = c.execute("SELECT COUNT(*) n FROM observations").fetchone()["n"]
            pos = c.execute("SELECT COUNT(*) n FROM observations WHERE feedback='positive'").fetchone()["n"]
            neg = c.execute("SELECT COUNT(*) n FROM observations WHERE feedback='negative'").fetchone()["n"]
        return {"total": total, "positive": pos, "negative": neg, "none": total - pos - neg}

    # -- internals ---------------------------------------------------------

    def _row(self, r: sqlite3.Row) -> Observation:
        return Observation(
            content_hash=r["content_hash"],
            content=r["content"],
            metadata_json=r["metadata_json"],
            embedding=r["embedding"],
            feedback=r["feedback"],
            provider=r["provider"],
            created_at=r["created_at"],
        )
