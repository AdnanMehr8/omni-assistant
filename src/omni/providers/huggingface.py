"""Live provider for Hugging Face Inference API."""
from __future__ import annotations

from typing import Any
import httpx

from omni.providers.base import (
    Completion, ProviderBase, ProviderNotConfigured, RateLimitHit, ProviderError, now_ms,
)


class HuggingfaceProvider(ProviderBase):
    name = "huggingface"
    display_name = "Hugging Face Inference"
    base_url = "https://api-inference.huggingface.co/models"
    env_key = "HUGGINGFACE_API_KEY"
    capabilities = {"text", "embeddings", "open_models", "image_gen"}
    rate_limit_per_min = 30
    default_model = "meta-llama/Meta-Llama-3-8B-Instruct"

    def _headers(self) -> dict[str, str]:
        import os
        v = os.environ.get(self.env_key or "", "").strip()
        if not v:
            raise ProviderNotConfigured(f"{self.name}: {self.env_key} is not set")
        return {"Authorization": f"Bearer {v}", "Content-Type": "application/json"}

    def complete(self, messages: list[dict], **kw: Any) -> Completion:
        t0 = now_ms()
        # HF Inference API exposes task-specific endpoints; the chat completions
        # endpoint is not standardized. For simplicity we send the last user
        # message to the model `text-generation` task.
        last = next((m for m in reversed(messages) if m.get("role") == "user"), {"content": ""})
        body = {"inputs": last.get("content", ""), "parameters": {"max_new_tokens": 512}}
        try:
            r = httpx.post(f"{self.base_url}/{kw.get('model', self.default_model)}",
                           json=body, headers=self._headers(), timeout=60.0)
        except httpx.HTTPError as e:
            raise ProviderError(f"{self.name}: transport error: {e}") from e
        if r.status_code == 429:
            raise RateLimitHit(f"{self.name}: 429 {r.text[:120]}")
        if r.status_code >= 400:
            raise ProviderError(f"{self.name}: {r.status_code} {r.text[:120]}")
        j = r.json()
        text = ""
        if isinstance(j, list) and j and "generated_text" in j[0]:
            text = j[0]["generated_text"]
        elif isinstance(j, dict) and "generated_text" in j:
            text = j["generated_text"]
        return Completion(
            text=text, provider=self.name,
            model=kw.get("model", self.default_model),
            tokens_in=len(last.get("content", "")) // 4,
            tokens_out=len(text) // 4,
            latency_ms=now_ms() - t0,
        )
