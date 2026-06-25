"""OMNI token-bucket rate limiter.

A token bucket refills at `rate_per_min / 60` tokens per second, up to `capacity`.
A request consumes one (or more) tokens. When the bucket is empty, the request
is rejected until the next refill.

This module is intentionally synchronous + thread-safe (Lock) — it lives in
the daemon's request path and must not block on I/O.
"""
from __future__ import annotations

import threading
import time


class TokenBucket:
    """Standard token-bucket rate limiter.

    Args:
        rate_per_min: refill rate (tokens / minute)
        capacity:     max tokens (defaults to `rate_per_min`)
    """

    def __init__(self, rate_per_min: int, capacity: int | None = None) -> None:
        if rate_per_min <= 0:
            raise ValueError("rate_per_min must be > 0")
        self.rate_per_min = rate_per_min
        self.capacity = capacity or rate_per_min
        self._tokens = float(self.capacity)
        self._last = time.monotonic()
        self._lock = threading.Lock()

    # -- internal ----------------------------------------------------------

    def _refill_locked(self) -> None:
        now = time.monotonic()
        elapsed = now - self._last
        self._last = now
        # tokens per second
        rate = self.rate_per_min / 60.0
        self._tokens = min(float(self.capacity), self._tokens + elapsed * rate)

    # -- public ------------------------------------------------------------

    def try_consume(self, n: int = 1) -> bool:
        """Try to consume `n` tokens. Returns True on success, False if empty."""
        if n <= 0:
            return True
        with self._lock:
            self._refill_locked()
            if self._tokens >= n:
                self._tokens -= n
                return True
            return False

    def available(self) -> float:
        """Current (possibly fractional) token count after refill."""
        with self._lock:
            self._refill_locked()
            return self._tokens

    def seconds_until_available(self, n: int = 1) -> float:
        """Seconds until `n` tokens are available. 0.0 if already available."""
        with self._lock:
            self._refill_locked()
            if self._tokens >= n:
                return 0.0
            needed = n - self._tokens
            rate = self.rate_per_min / 60.0
            return needed / max(rate, 1e-9)

    def reset(self) -> None:
        """Reset the bucket to full. Used by tests."""
        with self._lock:
            self._tokens = float(self.capacity)
            self._last = time.monotonic()
