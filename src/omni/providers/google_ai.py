"""Live provider for Google AI Studio (Gemini)."""
from __future__ import annotations

from typing import Any
import httpx

from omni.providers.base import (
    Completion, ProviderBase, ProviderNotConfigured, RateLimitHit, ProviderError, now_ms,
)


class GoogleAIProvider(ProviderBase):
    name = "google_ai"
    display_name = "Google AI Studio"
    base_url = "https://generativelanguage.googleapis.com/v1beta"
    env_key = "GOOGLE_AI_API_KEY"
    capabilities = {"text", "vision", "video", "long_context", "code"}
    rate_limit_per_min = 15
    default_model = "gemini-1.5-pro"

    def _params(self) -> dict[str, str]:
        import os
        v = os.environ.get(self.env_key or "", "").strip()
        if not v:
            raise ProviderNotConfigured(f"{self.name}: {self.env_key} is not set")
        return {"key": v}

    def complete(self, messages: list[dict], **kw: Any) -> Completion:
        t0 = now_ms()
        model = kw.get("model", self.default_model)
        # Gemini uses a different message shape; here we convert OpenAI-style to Gemini contents.
        contents = []
        for m in messages:
            contents.append({"role": m.get("role", "user"),
                             "parts": [{"text": m.get("content", "")}]})
        body = {"contents": contents}
        try:
            r = httpx.post(
                f"{self.base_url}/models/{model}:generateContent",
                params=self._params(), json=body, timeout=30.0,
            )
        except httpx.HTTPError as e:
            raise ProviderError(f"{self.name}: transport error: {e}") from e
        if r.status_code == 429:
            raise RateLimitHit(f"{self.name}: 429 {r.text[:120]}")
        if r.status_code >= 400:
            raise ProviderError(f"{self.name}: {r.status_code} {r.text[:120]}")
        j = r.json()
        text = ""
        for c in j.get("candidates", []):
            for part in (c.get("content") or {}).get("parts", []):
                if "text" in part:
                    text += part["text"]
        usage = j.get("usageMetadata", {}) or {}
        return Completion(
            text=text, provider=self.name, model=model,
            tokens_in=int(usage.get("promptTokenCount", 0)),
            tokens_out=int(usage.get("candidatesTokenCount", 0)),
            latency_ms=now_ms() - t0,
        )
