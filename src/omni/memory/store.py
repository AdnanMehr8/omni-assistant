"""ContinuousLearning — spec §2 class.

Wraps the SqliteStore (always) and ChromaDB (optional). On every interaction:
  1. Compute content_hash = SHA256(query + response)[:16]
  2. Embed (sentence-transformers local; mock fallback)
  3. Upsert into SQLite (relational + FTS5)
  4. If chroma_path is set and chromadb is importable, also write there
  5. The Curator decides whether to keep / dedupe / evict
"""
from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path
from typing import Any

from omni.memory.curator import Curator
from omni.memory.embeddings import embed_text
from omni.memory.sqlite_store import Observation, SqliteStore
from omni.providers.base import ProviderBase


def _content_hash(query: str, response: str) -> str:
    h = hashlib.sha256()
    h.update(query.encode("utf-8"))
    h.update(b"\x00")
    h.update(response.encode("utf-8"))
    return h.hexdigest()[:16]


class ContinuousLearning:
    """Stores every interaction. Used by `chat` and `POST /feedback`."""

    def __init__(self, db_path: str | Path = "data/omni.db", chroma_path: str | Path | None = None) -> None:
        self.sql = SqliteStore(db_path)
        self.chroma_path = str(chroma_path) if chroma_path else None
        self._chroma = None
        self._chroma_collection = None
        self.curator = Curator()
        if self.chroma_path:
            self._try_init_chroma()

    def _try_init_chroma(self) -> None:
        try:
            import chromadb  # type: ignore
        except Exception:
            return
        try:
            client = chromadb.PersistentClient(path=self.chroma_path)
            self._chroma = client
            self._chroma_collection = client.get_or_create_collection("omni_memory")
        except Exception:
            self._chroma = None
            self._chroma_collection = None

    def learn_from_interaction(
        self,
        query: str,
        response: str,
        provider_used: str,
        user_feedback: str = "none",
        task_type: str = "general",
    ) -> Observation | None:
        if not self.curator.should_persist(query, response, user_feedback):
            return None
        chash = _content_hash(query, response)
        existing = self.sql.get(chash)
        if existing:
            # Promote the record: keep the better feedback, bump created_at.
            if user_feedback == "positive" and existing.feedback != "positive":
                self.sql.update_feedback(chash, "positive")
            return existing

        embedding = embed_text(query + " " + response)
        obs = Observation(
            content_hash=chash,
            content=f"Q: {query}\nA: {response}",
            metadata_json=json.dumps({
                "task_type": task_type,
                "provider": provider_used,
            }),
            embedding=json.dumps(embedding),
            feedback=user_feedback,
            provider=provider_used,
            created_at=time.time(),
        )
        self.sql.upsert(obs)
        if self._chroma_collection is not None:
            try:
                self._chroma_collection.upsert(
                    ids=[chash],
                    documents=[obs.content],
                    embeddings=[embedding],
                    metadatas=[{"feedback": obs.feedback, "provider": obs.provider,
                                "task_type": task_type, "created_at": obs.created_at}],
                )
            except Exception:
                # ChromaDB write failure is non-fatal — SQLite is the durable store.
                pass
        return obs

    def similarity_search(self, query_embedding: list[float], k: int = 5) -> list[dict]:
        """Vector search. If ChromaDB is available, use it; otherwise empty."""
        if self._chroma_collection is None:
            return []
        try:
            r = self._chroma_collection.query(query_embeddings=[query_embedding], n_results=k)
        except Exception:
            return []
        out: list[dict] = []
        for i, doc in enumerate((r.get("documents") or [[]])[0]):
            meta = ((r.get("metadatas") or [[]])[0] or [{}])[i]
            out.append({"content": doc, "metadata": meta, "distance": ((r.get("distances") or [[]])[0] or [None])[i]})
        return out

    def search_lexical(self, query: str, k: int = 5) -> list[Observation]:
        return self.sql.search_fts(query, k)

    def update_feedback(self, content_hash: str, feedback: str) -> bool:
        return self.sql.update_feedback(content_hash, feedback)

    def stats(self) -> dict:
        return self.sql.stats()
