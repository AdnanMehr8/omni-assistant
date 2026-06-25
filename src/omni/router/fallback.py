"""3-tier fallback chain (9router pattern: Subscription → Cheap → Free).

Wraps a list of (provider, on_error) callables; on the first success it returns;
on each error it walks the chain, calling the breaker/failure tracker.
"""
from __future__ import annotations

import logging
from typing import Callable, Iterable

from omni.providers.base import Completion, ProviderBase, ProviderError, RateLimitHit

log = logging.getLogger("omni.fallback")


class FallbackChain:
    """Try each provider in order; on ProviderError, advance; on success, return.

    On a 429 (RateLimitHit), advance WITHOUT recording a hard failure (the
    provider is alive, just rate-limited). On a 5xx/timeout (ProviderError),
    record a failure for the breaker.
    """

    def __init__(self, providers: Iterable[ProviderBase], on_failure=None) -> None:
        self._providers = list(providers)
        self._on_failure = on_failure

    def call(self, messages: list[dict], **kw) -> Completion:
        last_error: Exception | None = None
        for p in self._providers:
            try:
                c = p.complete(messages, **kw)
                return c
            except RateLimitHit as e:
                last_error = e
                log.debug("fallback: %s rate-limited: %s", p.name, e)
                continue
            except ProviderError as e:
                last_error = e
                if self._on_failure:
                    self._on_failure(p.name)
                log.debug("fallback: %s error: %s", p.name, e)
                continue
        # Nothing succeeded; raise the last error (or a generic one).
        if last_error is None:
            raise ProviderError("fallback: no providers available")
        raise last_error
