"""ModelRouter — capability-based task routing (spec §1).

Pipeline:
  filter_healthy  →  filter_rate_available  →  rank_by_capability  →  load_balance

The router consults:
  - `routing_matrix.yaml` for task-specific (primary, fallback) ordering
  - the `ProviderRegistry` for capability metadata
  - the `RateLimitManager` for token-bucket + breaker state
  - the `ProviderBase` instances for live/mock dispatch
"""
from __future__ import annotations

import logging
import threading
from itertools import cycle
from typing import Any, Iterable

from omni.providers.base import (
    Completion,
    ProviderBase,
    ProviderNotConfigured,
    RateLimitHit,
    ProviderError,
)
from omni.providers.mock import MockProvider
from omni.ratelimit.manager import RateLimitManager
from omni.router.catalog import ProviderMeta, ProviderRegistry
from omni.router.fallback import FallbackChain
from omni.router.routing_matrix import task_providers

log = logging.getLogger("omni.router")

# Registry of provider class imports (keyed by registry key). We resolve at
# instantiation time so the router can construct any live provider from its
# name without an explicit dependency on every module.
_PROVIDER_CLASSES: dict[str, type] = {}


def _load_provider_classes() -> None:
    """Lazy import all provider modules to populate `_PROVIDER_CLASSES`."""
    if _PROVIDER_CLASSES:
        return
    from omni.providers import nvidia_nim, groq, together, fireworks, google_ai
    from omni.providers import openrouter, huggingface, replicate, cloudflare
    from omni.providers import mock as _mock  # noqa: F401
    for mod in (nvidia_nim, groq, together, fireworks, google_ai,
                openrouter, huggingface, replicate, cloudflare):
        for attr in vars(mod).values():
            if isinstance(attr, type) and issubclass(attr, ProviderBase) and attr is not ProviderBase:
                _PROVIDER_CLASSES[attr.name] = attr


class ModelRouter:
    """Distribute tasks across providers based on capability + rate + health.

    `route_request()` returns a `ProviderBase` instance ready to be called.
    For full chained calls (with fallback), use `chat()`.
    """

    def __init__(
        self,
        registry: ProviderRegistry,
        rate_mgr: RateLimitManager,
        live_only: bool | None = None,
    ) -> None:
        self.registry = registry
        self.rate_mgr = rate_mgr
        from omni.config import get_settings
        self._live_only = live_only if live_only is not None else get_settings().flags.live
        self._instances: dict[str, ProviderBase] = {}
        self._rr: dict[str, "cycle"] = {}
        self._rr_lock = threading.Lock()
        _load_provider_classes()

    # -- instance cache ---------------------------------------------------

    def _instance(self, key: str) -> ProviderBase | None:
        if key in self._instances:
            return self._instances[key]
        cls = _PROVIDER_CLASSES.get(key)
        if cls is None:
            return None
        inst = cls()
        self._instances[key] = inst
        return inst

    def mock(self) -> ProviderBase:
        return self._instance("mock") or MockProvider()

    # -- pipeline ---------------------------------------------------------

    def filter_healthy(self, candidates: Iterable[ProviderBase]) -> list[ProviderBase]:
        # In mock-mode the "healthy" notion is degenerate; the breaker is closed
        # for unconfigured/mock, so this is a passthrough.
        return [c for c in candidates if c.name == "mock"
                or self.rate_mgr.breaker(c.name).allow()]

    def filter_rate_available(self, candidates: Iterable[ProviderBase]) -> list[ProviderBase]:
        out: list[ProviderBase] = []
        for c in candidates:
            b = self.rate_mgr.bucket(c.name)
            if b is None or b.try_consume(0):  # peek only
                out.append(c)
        return out

    def rank_by_capability(self, candidates: Iterable[ProviderBase], task_complexity: str) -> list[ProviderBase]:
        # Lower priority number = preferred (per providers.yaml).
        def _key(p: ProviderBase) -> tuple[int, int]:
            meta = self.registry.get(p.name)
            prio = meta.priority if meta else 99
            return (0 if p.name != "mock" else 1, prio)
        return sorted(candidates, key=_key)

    def load_balance(self, candidates: list[ProviderBase], urgency: str) -> ProviderBase:
        if not candidates:
            return self.mock()
        if urgency == "high" or len(candidates) == 1:
            return candidates[0]
        with self._rr_lock:
            key = "|".join(c.name for c in candidates)
            if key not in self._rr:
                self._rr[key] = cycle(candidates)
            return next(self._rr[key])  # type: ignore[return-value]

    def route_request(
        self,
        task_complexity: str = "low",
        modality: str = "text",
        urgency: str = "normal",
        task_label: str | None = None,
    ) -> ProviderBase:
        """Pick a provider per the spec pipeline. Always returns a usable provider
        (falls back to mock if nothing else works)."""
        # Start with all provider instances that are configured (or mock).
        all_provs: list[ProviderBase] = []
        for meta in self.registry.all():
            inst = self._instance(meta.key) or (self.mock() if meta.key == "mock" else None)
            if inst is None:
                continue
            if not self._live_only and meta.key != "mock":
                # In mock mode we still surface live providers for tracing, but
                # the router prefers mock below. We include them for capability
                # matching, but the load_balance will pick the highest-priority
                # one, and if it's a live one, callers handle the unconfigured
                # case via the FallbackChain.
                pass
            all_provs.append(inst)

        # Filter by capability
        capable = [p for p in all_provs
                   if (p.name == "mock") or (modality in p.capabilities)
                   or (task_complexity in (p.capabilities or set()))]
        # In mock mode (OMNI_LIVE=0), ONLY the Mock provider is eligible.
        # Without this gate, a configured live provider (e.g. NVIDIA_NIM_API_KEY
        # present in .env) is still selected, and any HTTP hiccup then raises
        # straight to the user instead of returning the deterministic canned
        # response that the mock-mode tutorial promises.
        if not self._live_only:
            mock_inst = self.mock()
            capable = [mock_inst]
        else:
            # Live mode: drop unconfigured live providers up front (they'd just
            # raise ProviderNotConfigured and waste a network round-trip).
            capable = [p for p in capable if p.name == "mock" or p.is_configured()]  # type: ignore[union-attr]  # noqa: E501
        # Filter by health + rate
        capable = self.filter_healthy(capable)
        capable = self.filter_rate_available(capable)
        # Rank
        ranked = self.rank_by_capability(capable, task_complexity)
        if not ranked:
            return self.mock()
        return self.load_balance(ranked, urgency)

    # -- end-to-end chat with fallback ------------------------------------

    def chat(self, messages: list[dict], task_label: str = "general",
             task_complexity: str = "low", modality: str = "text",
             urgency: str = "normal", **kw: Any) -> Completion:
        """Pick providers per the routing matrix, fall back on failure.

        If a task label is known, we honor the matrix's primary/fallback order.
        Otherwise we fall through to `route_request` for capability-only matching.
        """
        primary, fallback = task_providers(task_label) if task_label else ([], [])
        ordered_keys: list[str] = []
        ordered_keys.extend(primary)
        ordered_keys.extend(fallback)
        # De-dup
        seen = set()
        ordered_keys = [k for k in ordered_keys if not (k in seen or seen.add(k))]

        candidates: list[ProviderBase] = []
        for key in ordered_keys:
            inst = self._instance(key)
            if inst is None:
                continue
            if inst.name != "mock" and not inst.is_configured():
                # In live mode, we still consider unconfigured providers (the
                # call will raise ProviderNotConfigured and the chain will
                # advance). In mock mode we skip them.
                if not self._live_only:
                    continue
            candidates.append(inst)

        # Always append mock as the last-resort candidate.
        if not candidates or candidates[-1].name != "mock":
            candidates.append(self.mock())

        chain = FallbackChain(
            candidates,
            on_failure=lambda n: self.rate_mgr.record_failure(n),
        )
        try:
            return chain.call(messages, **kw)
        except ProviderNotConfigured as e:
            # All candidates unconfigured → use mock with routing trace.
            return self.mock().complete(
                messages,
                would_call=primary[0] if primary else "mock",
                reason=f"all unconfigured: {e}",
                task_complexity=task_complexity,
                modality=modality,
                **kw,
            )
