"""OMNI provider subsystem.

Each provider is a thin subclass of `ProviderBase` (see `base.py`). The default
MockProvider runs end-to-end with zero configuration. Live providers make real
HTTP calls when `OMNI_LIVE=1` and a corresponding API key is present.
"""
from __future__ import annotations

from omni.providers.base import (
    Completion,
    ProviderBase,
    ProviderError,
    ProviderNotConfigured,
    RateLimitHit,
)

__all__ = [
    "Completion",
    "ProviderBase",
    "ProviderError",
    "ProviderNotConfigured",
    "RateLimitHit",
]
