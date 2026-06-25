"""Live provider for Together AI (https://api.together.xyz)."""
from __future__ import annotations

from typing import Any
import httpx

from omni.providers.base import (
    Completion, ProviderBase, ProviderNotConfigured, RateLimitHit, ProviderError, now_ms,
)


class TogetherProvider(ProviderBase):
    name = "together"
    display_name = "Together AI"
    base_url = "https://api.together.xyz/v1"
    env_key = "TOGETHER_API_KEY"
    capabilities = {"text", "code", "embeddings", "fallback"}
    rate_limit_per_min = 60
    default_model = "meta-llama/Meta-Llama-3.1-70B-Instruct-Turbo"

    def _headers(self) -> dict[str, str]:
        import os
        v = os.environ.get(self.env_key or "", "").strip()
        if not v:
            raise ProviderNotConfigured(f"{self.name}: {self.env_key} is not set")
        return {"Authorization": f"Bearer {v}", "Content-Type": "application/json"}

    def complete(self, messages: list[dict], **kw: Any) -> Completion:
        t0 = now_ms()
        body = {"model": kw.get("model", self.default_model), "messages": messages}
        try:
            r = httpx.post(f"{self.base_url}/chat/completions", json=body,
                           headers=self._headers(), timeout=30.0)
        except httpx.HTTPError as e:
            raise ProviderError(f"{self.name}: transport error: {e}") from e
        if r.status_code == 429:
            raise RateLimitHit(f"{self.name}: 429 {r.text[:120]}")
        if r.status_code >= 400:
            raise ProviderError(f"{self.name}: {r.status_code} {r.text[:120]}")
        j = r.json()
        text = (j.get("choices") or [{}])[0].get("message", {}).get("content", "") or ""
        usage = j.get("usage", {}) or {}
        return Completion(
            text=text, provider=self.name, model=j.get("model", self.default_model),
            tokens_in=int(usage.get("prompt_tokens", 0)),
            tokens_out=int(usage.get("completion_tokens", 0)),
            latency_ms=now_ms() - t0,
        )
