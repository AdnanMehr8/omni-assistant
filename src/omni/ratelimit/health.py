"""Provider health monitor — periodic async pings.

Used by the daemon (lifecycle.start). For mock/unconfigured providers we
synthesize a healthy state without doing any network I/O.
"""
from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass
from typing import Iterable

import httpx

from omni.ratelimit.circuit_breaker import CircuitBreaker


@dataclass
class HealthStatus:
    state: str           # "healthy" | "degraded" | "unhealthy" | "unconfigured" | "mock"
    latency_ms: int
    last_check_ts: float
    detail: str = ""


class HealthMonitor:
    """Pings each provider's /models (or health) endpoint every `interval_sec`."""

    def __init__(
        self,
        providers: Iterable,
        breakers: dict[str, CircuitBreaker],
        interval_sec: float = 300.0,
    ) -> None:
        self._providers = list(providers)
        self._breakers = breakers
        self.interval_sec = interval_sec
        self._status: dict[str, HealthStatus] = {}
        self._task: asyncio.Task | None = None
        self._stop = asyncio.Event()

    def status(self) -> dict[str, dict]:
        return {k: vars(v) for k, v in self._status.items()}

    async def start(self) -> None:
        if self._task is not None:
            return
        self._task = asyncio.create_task(self._loop(), name="omni.health-monitor")

    async def stop(self) -> None:
        self._stop.set()
        if self._task:
            await self._task
            self._task = None

    async def check_once(self) -> None:
        for p in self._providers:
            self._status[p.name] = await self._ping(p)

    # -- internals ---------------------------------------------------------

    async def _loop(self) -> None:
        while not self._stop.is_set():
            await self.check_once()
            try:
                await asyncio.wait_for(self._stop.wait(), timeout=self.interval_sec)
            except asyncio.TimeoutError:
                pass

    async def _ping(self, provider) -> HealthStatus:
        # Mock + unconfigured: synthesize a deterministic status.
        if provider.name == "mock":
            return HealthStatus("mock", 0, time.time(), "deterministic")
        if not provider.is_configured():
            return HealthStatus("unconfigured", 0, time.time(), "no API key set")
        # Live provider — best-effort ping on the base_url. Treat 200/401/403 as
        # "endpoint reachable" (auth missing is normal during health check).
        t0 = time.monotonic()
        try:
            async with httpx.AsyncClient(timeout=5.0) as c:
                r = await c.get(provider.base_url)
            dt = int((time.monotonic() - t0) * 1000)
            if r.status_code < 500:
                return HealthStatus("healthy", dt, time.time(), f"HTTP {r.status_code}")
            return HealthStatus("degraded", dt, time.time(), f"HTTP {r.status_code}")
        except Exception as e:
            dt = int((time.monotonic() - t0) * 1000)
            # Open the breaker on connection error.
            cb = self._breakers.get(provider.name)
            if cb:
                cb.record_failure()
            return HealthStatus("unhealthy", dt, time.time(), str(e)[:200])
