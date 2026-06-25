"""Provider registry — loads provider metadata from config/providers.yaml.

The registry is the single source of truth for which providers exist, their
capabilities, and their rate limits. Both the router and the CLI consume it.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

import yaml


@dataclass
class ProviderMeta:
    key: str
    display_name: str
    env_key: str | None
    base_url: str
    rate_per_min: int
    capabilities: set[str]
    priority: int

    def is_configured(self) -> bool:
        if self.env_key is None:
            return True
        return bool(os.environ.get(self.env_key, "").strip())


class ProviderRegistry:
    def __init__(self, providers: list[ProviderMeta]) -> None:
        self._by_key: dict[str, ProviderMeta] = {p.key: p for p in providers}

    def all(self) -> list[ProviderMeta]:
        return list(self._by_key.values())

    def get(self, key: str) -> ProviderMeta | None:
        return self._by_key.get(key)

    def by_capability(self, cap: str) -> list[ProviderMeta]:
        return sorted(
            (p for p in self._by_key.values() if cap in p.capabilities),
            key=lambda p: p.priority,
        )

    # -- construction ------------------------------------------------------

    @staticmethod
    @lru_cache(maxsize=1)
    def load() -> "ProviderRegistry":
        from omni.config import CONFIG_DIR
        path = CONFIG_DIR / "providers.yaml"
        if not path.exists():
            return ProviderRegistry([])
        doc = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        items: list[ProviderMeta] = []
        for p in doc.get("providers", []):
            items.append(ProviderMeta(
                key=p["key"],
                display_name=p.get("display_name", p["key"]),
                env_key=p.get("env_key"),
                base_url=p.get("base_url", ""),
                rate_per_min=int(p.get("rate_per_min", 60)),
                capabilities=set(p.get("capabilities", [])),
                priority=int(p.get("priority", 5)),
            ))
        m = doc.get("mock", {}) or {}
        if m:
            items.append(ProviderMeta(
                key=m.get("key", "mock"),
                display_name=m.get("display_name", "Mock Provider"),
                env_key=None,
                base_url="<no-network>",
                rate_per_min=int(m.get("rate_per_min", 10000)),
                capabilities=set(m.get("capabilities", ["text"])),
                priority=int(m.get("priority", 0)),
            ))
        return ProviderRegistry(items)
