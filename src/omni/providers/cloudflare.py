"""Live provider for Cloudflare Workers AI."""
from __future__ import annotations

from typing import Any
import httpx

from omni.providers.base import (
    Completion, ProviderBase, ProviderNotConfigured, RateLimitHit, ProviderError, now_ms,
)


class CloudflareProvider(ProviderBase):
    name = "cloudflare"
    display_name = "Cloudflare Workers AI"
    base_url = "https://api.cloudflare.com/client/v4/accounts/{account}/ai/run"
    env_key = "CLOUDFLARE_API_TOKEN"
    capabilities = {"text", "edge", "low_latency", "embeddings"}
    rate_limit_per_min = 30
    default_model = "@cf/meta/llama-3.1-8b-instruct"

    def _base(self) -> str:
        import os
        account = os.environ.get("CLOUDFLARE_ACCOUNT_ID", "").strip()
        if not account:
            raise ProviderNotConfigured("CLOUDFLARE_ACCOUNT_ID is not set")
        return self.base_url.replace("{account}", account)

    def _headers(self) -> dict[str, str]:
        import os
        v = os.environ.get(self.env_key or "", "").strip()
        if not v:
            raise ProviderNotConfigured(f"{self.name}: {self.env_key} is not set")
        return {"Authorization": f"Bearer {v}", "Content-Type": "application/json"}

    def complete(self, messages: list[dict], **kw: Any) -> Completion:
        t0 = now_ms()
        last = next((m for m in reversed(messages) if m.get("role") == "user"), {"content": ""})
        body = {"prompt": last.get("content", "")}
        try:
            r = httpx.post(f"{self._base()}/{kw.get('model', self.default_model)}",
                           json=body, headers=self._headers(), timeout=30.0)
        except httpx.HTTPError as e:
            raise ProviderError(f"{self.name}: transport error: {e}") from e
        if r.status_code == 429:
            raise RateLimitHit(f"{self.name}: 429 {r.text[:120]}")
        if r.status_code >= 400:
            raise ProviderError(f"{self.name}: {r.status_code} {r.text[:120]}")
        j = r.json()
        text = (j.get("result") or {}).get("response", "") or str(j.get("result", ""))
        return Completion(
            text=text, provider=self.name, model=kw.get("model", self.default_model),
            latency_ms=now_ms() - t0,
        )
