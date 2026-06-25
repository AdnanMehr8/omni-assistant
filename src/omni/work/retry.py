"""Retry policy helpers for Celery tasks (exponential backoff with jitter)."""
from __future__ import annotations

import random


def exp_backoff(attempt: int, base: float = 5.0, cap: float = 600.0) -> float:
    """Exponential backoff with full jitter (AWS-style).

    `attempt` is 0-indexed: first retry is `attempt=0`.
    Returns seconds to wait.
    """
    expo = min(cap, base * (2 ** attempt))
    return random.uniform(0, expo)
