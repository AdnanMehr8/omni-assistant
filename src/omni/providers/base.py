"""Provider base class and exceptions for OMNI-ASSISTANT.

All provider adapters (live + mock) subclass `ProviderBase` so the router and
rate-limiter can treat them uniformly. The contract is intentionally minimal:
  - `complete(messages, **kw) -> Completion`     — single-shot request
  - `stream(messages, **kw) -> Iterator[str]`   — token-by-token
  - `embed(text) -> list[float]`                — single embedding
  - `capabilities`, `rate_limit_per_min`        — declared at class level
  - `name`, `is_configured()`                   — identity + readiness

`Completion` carries the response text plus telemetry used by the router's
routing-decision trace, the memory module's provenance, and the CLI's
verbose output.
"""
from __future__ import annotations

import abc
import hashlib
import os
import time
from dataclasses import dataclass, field
from typing import Iterator, Any


# -----------------------------------------------------------------------------
# Errors
# -----------------------------------------------------------------------------

class ProviderError(Exception):
    """A provider failed in a way the router should not retry on the same key.
    For example: 5xx response, timeout, auth error, malformed body."""


class RateLimitHit(ProviderError):
    """A provider returned 429 / quota-exceeded. Triggers circuit breaker + fallback."""


class ProviderNotConfigured(ProviderError):
    """Provider has no API key (or env var is empty). The router should skip it."""


# -----------------------------------------------------------------------------
# Completion
# -----------------------------------------------------------------------------

@dataclass
class Completion:
    """Response from a provider's `complete()` call.

    Attributes:
        text:         the response text (may be empty if streaming-only).
        provider:     provider name (e.g. "mock", "groq").
        model:        model id used (e.g. "llama-3.1-70b-versatile").
        tokens_in:    input token count (best-effort; 0 if unknown).
        tokens_out:   output token count (best-effort; 0 if unknown).
        routing_decision: dict with provider-selection metadata for tracing.
        latency_ms:   wall-clock latency of the call.
        extra:        provider-specific metadata (e.g. logprobs, finish_reason).
    """
    text: str
    provider: str
    model: str = ""
    tokens_in: int = 0
    tokens_out: int = 0
    routing_decision: dict[str, Any] = field(default_factory=dict)
    latency_ms: int = 0
    extra: dict[str, Any] = field(default_factory=dict)


# -----------------------------------------------------------------------------
# Base class
# -----------------------------------------------------------------------------

class ProviderBase(abc.ABC):
    """Abstract base for all OMNI providers.

    Subclasses must implement `complete` and (for embedders) `embed`.
    `stream` is provided as a default that yields a single chunk of the full
    response; live providers should override it with real SSE parsing.
    """

    # Identity (override)
    name: str = ""
    display_name: str = ""
    base_url: str = ""
    env_key: str | None = None  # name of env var holding the API key

    # Capabilities (override)
    capabilities: set[str] = set()

    # Rate limit (override; tokens per minute)
    rate_limit_per_min: int = 0

    # Default model (override)
    default_model: str = ""

    def __init__(self) -> None:
        if not self.name:
            raise ValueError(f"{type(self).__name__} must set .name")
        if not self.display_name:
            self.display_name = self.name

    # --- Identity / readiness ------------------------------------------------

    def is_configured(self) -> bool:
        """True if the provider has an API key (or never needs one)."""
        if self.env_key is None:
            return True  # mock / always-on
        return bool(os.environ.get(self.env_key, "").strip())

    # --- Abstract interface -------------------------------------------------

    @abc.abstractmethod
    def complete(self, messages: list[dict], **kw: Any) -> Completion:
        """Send `messages` to the provider and return a `Completion`."""
        raise NotImplementedError

    def stream(self, messages: list[dict], **kw: Any) -> Iterator[str]:
        """Default streaming: yield the full `complete()` text in 1+ chunks.
        Live providers override this with real SSE parsing.
        """
        c = self.complete(messages, **kw)
        if not c.text:
            return
        # Yield 3 chunks ending with the full text (so consumers get a sense of streaming).
        third = max(1, len(c.text) // 3)
        yield c.text[:third]
        yield c.text[third:third * 2]
        yield c.text[third * 2:]

    def embed(self, text: str) -> list[float]:
        """Return a 384-dim embedding. Mock default; live providers override."""
        return _deterministic_embed(text, dim=384)


# -----------------------------------------------------------------------------
# Helpers
# -----------------------------------------------------------------------------

def _deterministic_embed(text: str, dim: int = 384) -> list[float]:
    """Deterministic 384-dim pseudo-embedding seeded by SHA256(text).

    Used by MockProvider and as a fallback when sentence-transformers is missing.
    The vector is normalized to unit length so dot-product == cosine similarity.
    """
    seed = int.from_bytes(hashlib.sha256(text.encode("utf-8")).digest()[:8], "big")
    # Linear congruential generator — fast, deterministic, uniform.
    out: list[float] = []
    state = seed
    for _ in range(dim):
        state = (state * 6364136223846793005 + 1442695040888963407) & ((1 << 64) - 1)
        out.append(((state >> 33) / (1 << 31)) - 1.0)  # in [-1, 1]
    norm = sum(x * x for x in out) ** 0.5 or 1.0
    return [x / norm for x in out]


def hash_messages(messages: list[dict]) -> str:
    """Stable hash of a messages list — used as a deterministic seed."""
    h = hashlib.sha256()
    for m in messages:
        h.update(repr((m.get("role"), m.get("content"))).encode("utf-8"))
    return h.hexdigest()[:16]


def estimate_tokens(text: str) -> int:
    """Rough token estimate: 1 token per ~4 chars (English). Best-effort only."""
    return max(1, len(text) // 4)


def now_ms() -> int:
    return int(time.time() * 1000)
