"""Circuit breaker for provider fault isolation.

States: CLOSED (allow all) → OPEN (block all, wait cooldown) → HALF_OPEN (probe) → CLOSED/OPEN.
Lifted from the browser-use `watchdog_base.py` skip-until-reconnect pattern
(but here the trigger is request failures, not CDP socket death).
"""
from __future__ import annotations

import threading
import time


class CircuitBreaker:
    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half_open"

    def __init__(self, name: str = "", failure_threshold: int = 5, cooldown_sec: float = 60.0) -> None:
        self.name = name
        self.failure_threshold = max(1, failure_threshold)
        self.cooldown_sec = max(0.1, cooldown_sec)
        self._state = self.CLOSED
        self._failures = 0
        self._opened_at: float | None = None
        self._lock = threading.Lock()

    # -- public ------------------------------------------------------------

    @property
    def state(self) -> str:
        with self._lock:
            self._maybe_recover_locked()
            return self._state

    def allow(self) -> bool:
        with self._lock:
            self._maybe_recover_locked()
            if self._state in (self.CLOSED, self.HALF_OPEN):
                # HALF_OPEN allows exactly one probe (the next caller); we model
                # that by transitioning to OPEN immediately on allow in HALF_OPEN.
                if self._state == self.HALF_OPEN:
                    self._state = self.OPEN
                    self._opened_at = time.monotonic()
                return True
            return False

    def record_success(self) -> None:
        with self._lock:
            self._failures = 0
            self._state = self.CLOSED
            self._opened_at = None

    def record_failure(self) -> None:
        with self._lock:
            self._failures += 1
            if self._state == self.HALF_OPEN:
                # Probe failed — go back to OPEN with fresh cooldown.
                self._state = self.OPEN
                self._opened_at = time.monotonic()
            elif self._failures >= self.failure_threshold:
                self._state = self.OPEN
                self._opened_at = time.monotonic()

    # -- internal ----------------------------------------------------------

    def _maybe_recover_locked(self) -> None:
        if self._state == self.OPEN and self._opened_at is not None:
            if time.monotonic() - self._opened_at >= self.cooldown_sec:
                self._state = self.HALF_OPEN
                self._opened_at = None
