"""Continuous-work Celery tasks (spec §4.20)."""
from __future__ import annotations

import logging
import time

from omni.work.celery_app import app

log = logging.getLogger("omni.work")


@app.task(bind=True, max_retries=3, default_retry_delay=10)
def debug_task(self, label: str = "ping") -> dict:
    """A no-op task for testing the Celery pipeline. Returns a small dict."""
    return {"label": label, "ts": time.time(), "task_id": self.request.id}


@app.task(bind=True, max_retries=2, default_retry_delay=30)
def chat_task(self, messages: list[dict], task_label: str = "general") -> dict:
    """Run a chat completion via the router. Used for async chat."""
    from omni.router.catalog import ProviderRegistry
    from omni.ratelimit.manager import RateLimitManager
    from omni.router.router import ModelRouter
    registry = ProviderRegistry.load()
    rm = RateLimitManager(registry)
    r = ModelRouter(registry, rm)
    c = r.chat(messages, task_label=task_label)
    return {"text": c.text, "provider": c.provider, "model": c.model,
            "tokens_in": c.tokens_in, "tokens_out": c.tokens_out}


@app.task(bind=True, max_retries=3, default_retry_delay=60)
def crypto_scan_task(self, contract_path: str) -> dict:
    """Static-analysis scan of a Solidity file."""
    from omni.tools.crypto.contract_analyzer import analyze_contract
    with open(contract_path, "r", encoding="utf-8", errors="ignore") as f:
        src = f.read()
    rep = analyze_contract(src)
    rep["contract_path"] = contract_path
    return rep


@app.task(bind=True, max_retries=1, default_retry_delay=300)
def memory_maintenance_task(self) -> dict:
    """Nightly curator + eviction."""
    from omni.config import get_settings
    from omni.memory.store import ContinuousLearning
    s = get_settings()
    cl = ContinuousLearning(db_path=s.storage.db_path, chroma_path=None)
    evicted = cl.sql.evict_low_value(limit=50)
    return {"evicted": evicted, "stats": cl.stats()}


@app.task(bind=True, max_retries=1, default_retry_delay=60)
def health_ping_task(self) -> dict:
    """Hourly ping of each provider (just runs the health monitor once)."""
    from omni.config import get_settings
    from omni.ratelimit.health import HealthMonitor
    from omni.router.catalog import ProviderRegistry
    s = get_settings()
    from omni.ratelimit.circuit_breaker import CircuitBreaker
    registry = ProviderRegistry.load()
    breakers = {p.key: CircuitBreaker(name=p.key) for p in registry.all()}
    instances = []
    # Construct only provider classes for the registry (so the monitor has objects).
    for p_meta in registry.all():
        if p_meta.key == "mock":
            from omni.providers.mock import MockProvider
            instances.append(MockProvider())
        else:
            try:
                from omni.providers import nvidia_nim, groq, together, fireworks, google_ai
                from omni.providers import openrouter, huggingface, replicate, cloudflare
                cls = next((getattr(m, p_meta.key.replace("_", "") if False else
                                       {"nvidia_nim": nvidia_nim.NvidiaNimProvider,
                                        "groq": groq.GroqProvider,
                                        "together": together.TogetherProvider,
                                        "fireworks": fireworks.FireworksProvider,
                                        "google_ai": google_ai.GoogleAIProvider,
                                        "openrouter": openrouter.OpenRouterProvider,
                                        "huggingface": huggingface.HuggingfaceProvider,
                                        "replicate": replicate.ReplicateProvider,
                                        "cloudflare": cloudflare.CloudflareProvider}.get(p_meta.key))
                                   for m in (nvidia_nim, groq, together, fireworks, google_ai,
                                            openrouter, huggingface, replicate, cloudflare)
                                   if hasattr(m, p_meta.key.title().replace("_", "")) or True), None)
                if cls is not None:
                    instances.append(cls())
            except Exception:
                pass
    hm = HealthMonitor(instances, breakers, interval_sec=3600)
    import asyncio
    asyncio.run(hm.check_once())
    return hm.status()


@app.task(bind=True, max_retries=1, default_retry_delay=30)
def reembed_task(self) -> dict:
    """Stub for re-embedding observations whose embedding is stale. v0.1: no-op."""
    return {"status": "ok", "reembedded": 0}
