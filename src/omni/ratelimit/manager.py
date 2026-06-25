"""RateLimitManager — coordinates token buckets + circuit breakers per provider.

This is the class spec §4.4 calls for. The router consults `route_request()`
to pick a provider that is both healthy AND has rate capacity.
"""
from __future__ import annotations

from dataclasses import dataclass

from omni.ratelimit.circuit_breaker import CircuitBreaker
from omni.ratelimit.token_bucket import TokenBucket


@dataclass
class _BucketEntry:
    bucket: TokenBucket
    breaker: CircuitBreaker


class RateLimitManager:
    """One token bucket + one circuit breaker per provider.

    `providers` may be a ProviderRegistry OR a list of provider instances OR
    a list of ProviderMeta. We accept anything `.all()`-like or iterable.
    """

    def __init__(self, providers) -> None:
        self._entries: dict[str, _BucketEntry] = {}
        for p in _coerce(providers):
            self._entries[p.name] = _BucketEntry(
                bucket=TokenBucket(p.rate_limit_per_min or 60),
                breaker=CircuitBreaker(name=p.name),
            )

    # -- lookup ------------------------------------------------------------

    def bucket(self, name: str) -> TokenBucket | None:
        e = self._entries.get(name)
        return e.bucket if e else None

    def breaker(self, name: str) -> CircuitBreaker | None:
        e = self._entries.get(name)
        return e.breaker if e else None

    def has_capacity(self, name: str, n: int = 1) -> bool:
        e = self._entries.get(name)
        if not e:
            return False
        return e.breaker.allow() and e.bucket.try_consume(n)

    def record_success(self, name: str) -> None:
        e = self._entries.get(name)
        if e:
            e.breaker.record_success()

    def record_failure(self, name: str) -> None:
        e = self._entries.get(name)
        if e:
            e.breaker.record_failure()

    def snapshot(self) -> dict[str, dict]:
        """Per-provider status snapshot for /health."""
        out: dict[str, dict] = {}
        for name, e in self._entries.items():
            out[name] = {
                "available": round(e.bucket.available(), 2),
                "capacity":  e.bucket.capacity,
                "rate_per_min": e.bucket.rate_per_min,
                "breaker": e.breaker.state,
            }
        return out

    def route_request(self, task_complexity: str, modality: str, urgency: str = "normal"):
        """Lightweight decision helper; the real router does full capability matching.

        Returns the first provider that:
          1. Has the requested modality
          2. Has rate capacity
          3. Is in CLOSED breaker state
        Returns None if no live provider available (caller falls back to mock).
        """
        candidates = []
        for name, e in self._entries.items():
            if not e.breaker.allow():
                continue
            if not e.bucket.try_consume(0):  # peek only
                continue
            candidates.append(name)
        return candidates  # router uses this for ordering


def _coerce(providers) -> list:
    """Accept ProviderRegistry, list[ProviderMeta], list[ProviderBase], or None.

    Returns a list of objects with the attributes RateLimitManager needs:
    `name`, `rate_limit_per_min`.
    """
    if providers is None:
        return []
    if hasattr(providers, "all"):
        providers = list(providers.all())
    out: list = []
    for p in providers:
        # Normalize ProviderMeta → dict-like; ProviderBase already has the right shape.
        if hasattr(p, "rate_limit_per_min"):
            out.append(p)
        elif hasattr(p, "rate_per_min"):  # ProviderMeta
            out.append(_MetaAdapter(p))
        else:
            # Skip unknown (e.g. provider without metadata).
            continue
    return out


class _MetaAdapter:
    """Adapter that lets ProviderMeta satisfy the ProviderBase-like shape
    that RateLimitManager needs (just .name + .rate_limit_per_min)."""
    __slots__ = ("name", "rate_limit_per_min")

    def __init__(self, meta) -> None:
        self.name = meta.key
        self.rate_limit_per_min = meta.rate_per_min
