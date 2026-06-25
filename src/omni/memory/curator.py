"""Curator — decides what to persist vs discard (hermes-agent pattern).

Used on every `learn_from_interaction` call to keep memory lean and high-signal.
"""
from __future__ import annotations

import re

_TRIVIAL = re.compile(r"^\s*(hi|hello|hey|thanks|thank you|ok|okay|yes|no|sure)\b[.!]?\s*$", re.I)


class Curator:
    def should_persist(self, query: str, response: str, feedback: str) -> bool:
        """Return True if the interaction is worth remembering."""
        q = (query or "").strip()
        r = (response or "").strip()
        if not q or not r:
            return False
        if _TRIVIAL.match(q) and feedback in ("none", ""):
            return False
        if len(r) < 12 and feedback != "positive":
            return False
        # Negative feedback is still worth keeping as an anti-pattern.
        if feedback == "negative":
            return True
        # Trivial small talk with no feedback and very short answer: skip.
        return True

    def should_promote(self, observation) -> bool:
        # Stub — promote after N accesses (would need access counter column).
        return False

    def evict_candidates(self, limit: int = 10000) -> list[str]:
        # Stub — actual eviction runs in SqliteStore.evict_low_value.
        return []
