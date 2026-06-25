"""Live provider for Replicate (image/video generation)."""
from __future__ import annotations

from typing import Any
import httpx

from omni.providers.base import (
    Completion, ProviderBase, ProviderNotConfigured, RateLimitHit, ProviderError, now_ms,
)


class ReplicateProvider(ProviderBase):
    name = "replicate"
    display_name = "Replicate"
    base_url = "https://api.replicate.com/v1"
    env_key = "REPLICATE_API_KEY"
    capabilities = {"image_gen", "video_gen", "audio"}
    rate_limit_per_min = 30
    default_model = "black-forest-labs/flux-schnell"

    def _headers(self) -> dict[str, str]:
        import os
        v = os.environ.get(self.env_key or "", "").strip()
        if not v:
            raise ProviderNotConfigured(f"{self.name}: {self.env_key} is not set")
        return {"Authorization": f"Token {v}", "Content-Type": "application/json"}

    def complete(self, messages: list[dict], **kw: Any) -> Completion:
        t0 = now_ms()
        last = next((m for m in reversed(messages) if m.get("role") == "user"), {"content": ""})
        body = {"version": kw.get("model", self.default_model), "input": {"prompt": last.get("content", "")}}
        try:
            r = httpx.post(f"{self.base_url}/predictions", json=body,
                           headers=self._headers(), timeout=60.0)
        except httpx.HTTPError as e:
            raise ProviderError(f"{self.name}: transport error: {e}") from e
        if r.status_code == 429:
            raise RateLimitHit(f"{self.name}: 429 {r.text[:120]}")
        if r.status_code >= 400:
            raise ProviderError(f"{self.name}: {r.status_code} {r.text[:120]}")
        j = r.json()
        urls = j.get("output") or []
        text = "\n".join(urls) if isinstance(urls, list) else str(urls)
        return Completion(
            text=text or "[replicate: no output yet]", provider=self.name,
            model=kw.get("model", self.default_model), latency_ms=now_ms() - t0,
            extra={"replicate_id": j.get("id"), "status": j.get("status")},
        )
