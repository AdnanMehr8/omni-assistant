"""OpenClaw plugin descriptor exporter (spec §4.38).

Generates `provider.json` + `memory.json` files matching the OpenClaw
`openclaw.plugin.json` manifest format (see `openclaw-main/extensions/`).
"""
from __future__ import annotations

import json
from pathlib import Path

import yaml

from omni.config import CONFIG_DIR, DATA_DIR


def _load_providers_doc() -> dict:
    p = CONFIG_DIR / "providers.yaml"
    if not p.exists():
        return {}
    return yaml.safe_load(p.read_text(encoding="utf-8")) or {}


def export_descriptors(out_dir: str | Path) -> list[Path]:
    """Write `provider.json` + `memory.json` into `out_dir`. Returns paths written."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    providers = _load_providers_doc().get("providers", [])
    provider_keys = [p["key"] for p in providers]
    provider_envs = [p.get("env_key") for p in providers if p.get("env_key")]

    # provider.json — provider manifest
    provider_doc = {
        "id": "omni-providers",
        "kind": "provider",
        "version": "0.1.0",
        "activation": {"onStartup": True, "ifEnv": "OMNI_OPENCLAW=1"},
        "enabledByDefault": False,
        "providers": provider_keys,
        "modelSupport": {
            "modelPrefixes": [f"{k}/" for k in provider_keys],
        },
        "providerEndpoints": [
            {"endpointClass": p["key"], "hosts": []}
            for p in providers
        ],
        "modelCatalog": {
            "providers": {
                p["key"]: {"models": [{"id": p.get("default_model", f"{p['key']}/default")}]}
                for p in providers
            }
        },
        "setup": {"providers": [{"id": p["key"], "envVars": [p["env_key"]]}
                                  for p in providers if p.get("env_key")]},
        "contracts": {
            "providerCatalog": True,
            "routerBridge": True,
            "rateLimitAware": True,
        },
    }
    (out / "provider.json").write_text(json.dumps(provider_doc, indent=2), encoding="utf-8")

    # memory.json — memory + dreaming manifest
    memory_doc = {
        "id": "omni-memory",
        "kind": "memory",
        "version": "0.1.0",
        "activation": {"onStartup": True, "ifEnv": "OMNI_OPENCLAW=1"},
        "contracts": {
            "tools": [
                "memory_get", "memory_search", "memory_add",
                "memory_record_decision", "memory_forget", "memory_list_recent",
            ],
        },
        "dreaming": {
            "enabled": True,
            "phases": {
                "light": {"frequency": "0 3 * * *"},
                "rem":   {"frequency": "0 5 * * 0"},
                "deep":  {"frequency": "0 4 * * 1"},
            },
            "dedupeSimilarity": 0.82,
            "recencyHalfLifeDays": 14,
            "promotedSnippetTokens": 400,
            "storage": {"mode": "both", "sqlite": str(DATA_DIR / "omni.db"),
                        "chroma":  str(DATA_DIR / "chroma")},
        },
    }
    (out / "memory.json").write_text(json.dumps(memory_doc, indent=2), encoding="utf-8")

    return [out / "provider.json", out / "memory.json"]
