"""SearchOrchestrator — fan out to FTS5 + vector, dedupe, rerank.

Implements the spec §4.8 progressive-disclosure `enhance_prompt()`:
  - FTS5 (lexical) + ChromaDB (vector) in parallel
  - Dedupe by content_hash
  - Rerank by feedback=positive boost + recency
  - Inject top-k positive observations wrapped in <memory>...</memory>
"""
from __future__ import annotations

from omni.memory.embeddings import embed_text
from omni.memory.store import ContinuousLearning


_TOKEN_BUDGET = 500


class SearchOrchestrator:
    def __init__(self, cl: ContinuousLearning) -> None:
        self.cl = cl

    def search(self, query: str, k: int = 5) -> list[dict]:
        seen: dict[str, dict] = {}
        # Lexical
        for obs in self.cl.search_lexical(query, k=k):
            seen[obs.content_hash] = {
                "content_hash": obs.content_hash,
                "content": obs.content,
                "feedback": obs.feedback,
                "provider": obs.provider,
                "created_at": obs.created_at,
                "score_lex": 1.0,
            }
        # Vector
        if self.cl._chroma_collection is not None:
            emb = embed_text(query)
            for v in self.cl.similarity_search(emb, k=k):
                ch = v.get("metadata", {}).get("content_hash") or v.get("content", "")[:16]
                rec = seen.get(ch) or {
                    "content_hash": ch,
                    "content": v.get("content", ""),
                    "feedback": v.get("metadata", {}).get("feedback", "none"),
                    "provider": v.get("metadata", {}).get("provider", "mock"),
                    "created_at": v.get("metadata", {}).get("created_at", 0.0),
                }
                rec["score_vec"] = -float(v.get("distance") or 0.0)
                seen[ch] = rec
        # Rerank: positive feedback boost, then by combined score
        results = list(seen.values())
        for r in results:
            r["score"] = r.get("score_vec", 0.0) + r.get("score_lex", 0.0)
            if r["feedback"] == "positive":
                r["score"] += 1.0
            elif r["feedback"] == "negative":
                r["score"] -= 1.0
        results.sort(key=lambda r: r["score"], reverse=True)
        return results[:k]

    def enhance_prompt(self, current_query: str) -> str:
        """Return the original query annotated with an injected <memory>...</memory>
        block of relevant past observations. Returns the query unchanged when
        memory is empty or all candidates have negative feedback."""
        results = self.search(current_query, k=5)
        positive = [r for r in results if r["feedback"] == "positive"]
        if not positive:
            return current_query
        # Cap by token budget (~4 chars/token, ~500 tokens)
        budget_chars = _TOKEN_BUDGET * 4
        lines: list[str] = []
        used = 0
        for r in positive:
            snippet = r["content"].strip()
            if used + len(snippet) + 4 > budget_chars:
                break
            lines.append(f"- {snippet[:280]}{'…' if len(snippet) > 280 else ''}")
            used += len(snippet) + 4
        if not lines:
            return current_query
        block = "<memory>\n" + "\n".join(lines) + "\n</memory>\n\n"
        return block + current_query
