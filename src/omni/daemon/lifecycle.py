"""Daemon lifecycle — owns the HealthMonitor and the optional in-process scheduler."""
from __future__ import annotations

import logging
import multiprocessing
import os
import subprocess
import sys

from omni.config import get_settings
from omni.ratelimit.circuit_breaker import CircuitBreaker
from omni.ratelimit.health import HealthMonitor
from omni.router.catalog import ProviderRegistry

log = logging.getLogger("omni.daemon.lifecycle")


class DaemonState:
    """Holds long-lived daemon-side resources. Attached to `app.state.omni`."""

    def __init__(self) -> None:
        self.health: HealthMonitor | None = None
        self.scheduler_proc: subprocess.Popen | None = None

    async def start_health_monitor(self) -> None:
        s = get_settings()
        registry = ProviderRegistry.load()
        # Build provider instances for the ones we know about.
        from omni.providers.mock import MockProvider
        from omni.providers import nvidia_nim, groq, together, fireworks, google_ai
        from omni.providers import openrouter, huggingface, replicate, cloudflare
        instances = [MockProvider()]
        modmap = {
            "nvidia_nim": nvidia_nim.NvidiaNimProvider,
            "groq": groq.GroqProvider,
            "together": together.TogetherProvider,
            "fireworks": fireworks.FireworksProvider,
            "google_ai": google_ai.GoogleAIProvider,
            "openrouter": openrouter.OpenRouterProvider,
            "huggingface": huggingface.HuggingfaceProvider,
            "replicate": replicate.ReplicateProvider,
            "cloudflare": cloudflare.CloudflareProvider,
        }
        breakers = {p.key: CircuitBreaker(name=p.key) for p in registry.all()}
        for p_meta in registry.all():
            cls = modmap.get(p_meta.key)
            if cls is not None:
                try:
                    instances.append(cls())
                except Exception as e:
                    log.debug("skipped provider %s: %s", p_meta.key, e)
        self.health = HealthMonitor(instances, breakers, interval_sec=300)
        await self.health.start()

    async def stop_health_monitor(self) -> None:
        if self.health is not None:
            await self.health.stop()

    def start_scheduler_in_process(self) -> None:
        """Start `omni worker` + `omni beat` as child processes (best-effort)."""
        if self.scheduler_proc is not None:
            return
        # Beat first (small)
        beat = subprocess.Popen(
            [sys.executable, "-m", "omni", "beat", "--loglevel=INFO"],
            stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT,
        )
        # Worker next
        worker = subprocess.Popen(
            [sys.executable, "-m", "omni", "worker", "--loglevel=INFO", "--concurrency=2"],
            stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT,
        )
        self.scheduler_proc = (beat, worker)  # type: ignore[assignment]
        log.info("scheduler started: beat=%s worker=%s", beat.pid, worker.pid)
