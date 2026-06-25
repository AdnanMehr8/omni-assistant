"""Live provider adapter for Groq (https://console.groq.com).

Capability profile: text, streaming, code. Free tier: 30 req/min, generous tokens.
"""
from __future__ import annotations

from typing import Any, Iterator

import httpx

from omni.providers.base import (
    Completion, ProviderBase, ProviderNotConfigured, RateLimitHit, ProviderError,
    estimate_tokens, now_ms,
)


class GroqProvider(ProviderBase):
    name = "groq"
    display_name = "Groq"
    base_url = "https://api.groq.com/openai/v1"
    env_key = "GROQ_API_KEY"
    capabilities = {"text", "streaming", "code", "reasoning"}
    rate_limit_per_min = 30
    default_model = "llama-3.1-70b-versatile"

    def _headers(self) -> dict[str, str]:
        import os
        v = os.environ.get(self.env_key or "", "").strip()
        if not v:
            raise ProviderNotConfigured(f"{self.name}: {self.env_key} is not set")
        return {"Authorization": f"Bearer {v}", "Content-Type": "application/json"}

    def complete(self, messages: list[dict], **kw: Any) -> Completion:
        t0 = now_ms()
        body = {"model": kw.get("model", self.default_model), "messages": messages, "stream": False}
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
            text=text, provider=self.name,
            model=j.get("model", self.default_model),
            tokens_in=int(usage.get("prompt_tokens", 0)),
            tokens_out=int(usage.get("completion_tokens", 0)),
            latency_ms=now_ms() - t0,
        )

    def stream(self, messages: list[dict], **kw: Any) -> Iterator[str]:
        body = {"model": kw.get("model", self.default_model), "messages": messages, "stream": True}
        with httpx.stream("POST", f"{self.base_url}/chat/completions", json=body,
                          headers=self._headers(), timeout=30.0) as r:
            if r.status_code == 429:
                raise RateLimitHit(f"{self.name}: 429")
            for line in r.iter_lines():
                if not line or not line.startswith("data:"):
                    continue
                data = line[5:].strip()
                if data == "[DONE]":
                    return
                try:
                    import json
                    chunk = json.loads(data)
                except Exception:
                    continue
                delta = (chunk.get("choices") or [{}])[0].get("delta", {})
                piece = delta.get("content")
                if piece:
                    yield piece
