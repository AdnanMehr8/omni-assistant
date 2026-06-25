"""Embeddings — sentence-transformers (local) with deterministic mock fallback.

Default model: all-MiniLM-L6-v2 (384-dim) — matches our 384-dim schema.
"""
from __future__ import annotations

_MOCK_DIM = 384


def _deterministic_embed(text: str) -> list[float]:
    import hashlib
    seed = int.from_bytes(hashlib.sha256(text.encode("utf-8")).digest()[:8], "big")
    out: list[float] = []
    state = seed
    for _ in range(_MOCK_DIM):
        state = (state * 6364136223846793005 + 1442695040888963407) & ((1 << 64) - 1)
        out.append(((state >> 33) / (1 << 31)) - 1.0)
    norm = sum(x * x for x in out) ** 0.5 or 1.0
    return [x / norm for x in out]


def embed_text(text: str) -> list[float]:
    try:
        from sentence_transformers import SentenceTransformer  # type: ignore
    except Exception:
        return _deterministic_embed(text)
    try:
        model = SentenceTransformer("all-MiniLM-L6-v2")
        v = model.encode([text], normalize_embeddings=True)[0].tolist()
        if len(v) != _MOCK_DIM:
            return _deterministic_embed(text)
        return v
    except Exception:
        return _deterministic_embed(text)
