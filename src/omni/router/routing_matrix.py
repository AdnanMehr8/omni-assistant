"""Task→(primary,fallback) lookup from config/routing_matrix.yaml."""
from __future__ import annotations

from functools import lru_cache

import yaml

from omni.config import CONFIG_DIR


@lru_cache(maxsize=1)
def load_routing_matrix() -> dict:
    path = CONFIG_DIR / "routing_matrix.yaml"
    if not path.exists():
        return {}
    doc = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return doc.get("matrix", {})


def task_providers(task: str) -> tuple[list[str], list[str]]:
    """Return (primary, fallback) provider keys for a routing task label."""
    m = load_routing_matrix()
    if task not in m:
        return [], []
    return list(m[task].get("primary", [])), list(m[task].get("fallback", []))
