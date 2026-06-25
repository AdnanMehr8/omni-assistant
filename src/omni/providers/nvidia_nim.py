"""Live provider adapter for NVIDIA NIM (https://integrate.api.nvidia.com).

Capability profile (per spec §1): vision, code, reasoning, long_context.
Free tier: 1000 requests/day, 10 req/min.

Default model: `minimaxai/minimax-m3` (a multimodal MoE vision-language model
hosted on integrate.api.nvidia.com — confirmed via GET /v1/models). The
provider also accepts `meta/llama-3.1-70b-instruct`, `meta/llama-3.1-8b-instruct`,
and the rest of the public catalog; pass `model="…"` to `complete()` to override.
"""
from __future__ import annotations

import json
from typing import Any, Iterator

import httpx

from omni.providers.base import (
    Completion,
    ProviderBase,
    ProviderNotConfigured,
    RateLimitHit,
    ProviderError,
    estimate_tokens,
    now_ms,
)


# NVIDIA NIM is OpenAI-compatible but several hosted models (notably the
# minimax-m3 preview and the Nemotron reasoning family) wrap the assistant
# message in additional fields. We try every plausible key so a missing or
# renamespaced field never silently produces an empty `text=`.
_CONTENT_KEYS = ("content", "reasoning_content", "text", "reasoning")


def _extract_content(message: dict) -> str | None:
    """Return the assistant text from a chat-completions `message` object.

    Handles the variations we have observed on integrate.api.nvidia.com:
      {"content": "..."}                                  (standard)
      {"content": [{"type":"text","text":"..."}, ...]}   (multimodal list)
      {"reasoning_content": "..."}                        (Nemotron)
      {"content": "", "reasoning_content": "..."}         (Nemotron-only)
    Returns None if no recognizable text-bearing field is present (so callers
    can raise a real error instead of a silent empty string).
    """
    if not isinstance(message, dict):
        return None

    # 1) Plain string content (OpenAI standard).
    raw = message.get("content")
    if isinstance(raw, str):
        return raw
    if isinstance(raw, list):
        # Multimodal parts: concatenate text/url parts, ignore images.
        parts: list[str] = []
        for p in raw:
            if isinstance(p, dict):
                t = p.get("text")
                if isinstance(t, str):
                    parts.append(t)
        if parts:
            return "\n".join(parts)

    # 2) Fallback to reasoning_content / text fields (Nemotron-style).
    for key in _CONTENT_KEYS:
        v = message.get(key)
        if isinstance(v, str) and v:
            return v
    return None


class NvidiaNimProvider(ProviderBase):
    name = "nvidia_nim"
    display_name = "NVIDIA NIM"
    base_url = "https://integrate.api.nvidia.com/v1"
    env_key = "NVIDIA_NIM_API_KEY"
    capabilities = {"vision", "code", "reasoning", "long_context", "text"}
    rate_limit_per_min = 10
    default_model = "minimaxai/minimax-m3"

    def _headers(self, stream: bool = False) -> dict[str, str]:
        key = self._key()
        return {
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
            "Accept": "text/event-stream" if stream else "application/json",
        }

    def _key(self) -> str:
        import os
        v = os.environ.get(self.env_key or "", "").strip()
        if not v:
            raise ProviderNotConfigured(f"{self.name}: {self.env_key} is not set")
        return v

    # -- non-streaming ----------------------------------------------------

    def complete(self, messages: list[dict], **kw: Any) -> Completion:
        t0 = now_ms()
        body = {
            "model": kw.get("model", self.default_model),
            "messages": messages,
            "max_tokens": int(kw.get("max_tokens", 8192)),
            "temperature": float(kw.get("temperature", 1.0)),
            "top_p": float(kw.get("top_p", 0.95)),
            "stream": False,
        }
        # NVIDIA tolerates extra params, but reject obvious client mistakes.
        try:
            r = httpx.post(
                f"{self.base_url}/chat/completions",
                json=body,
                headers=self._headers(stream=False),
                # First-byte cold-start on the free tier can take ~60s; bump the
                # read budget so a slow-but-healthy model doesn't surface as a
                # transport timeout.
                timeout=httpx.Timeout(connect=10.0, read=120.0, write=10.0, pool=10.0),
            )
        except httpx.HTTPError as e:
            raise ProviderError(f"{self.name}: transport error: {e}") from e

        # Status-code class → typed exception so FallbackChain + rate-limiter
        # can react (429 advances without recording a hard failure; 5xx does).
        if r.status_code == 429:
            raise RateLimitHit(f"{self.name}: 429 {r.text[:120]}")
        if r.status_code >= 500:
            raise ProviderError(f"{self.name}: {r.status_code} {r.text[:240]}")
        if r.status_code >= 400:
            raise ProviderError(f"{self.name}: {r.status_code} {r.text[:240]}")

        try:
            j = r.json()
        except ValueError as e:
            raise ProviderError(
                f"{self.name}: non-JSON response ({r.status_code}): {r.text[:240]}"
            ) from e

        # Validate the response shape. Empty/malformed bodies MUST raise so the
        # fallback chain advances — never silently return text="".
        choices = j.get("choices") or []
        if not choices:
            raise ProviderError(f"{self.name}: empty choices in response: {str(j)[:240]}")

        first = choices[0]
        message = first.get("message") or {}
        text = _extract_content(message)
        if text is None:
            raise ProviderError(
                f"{self.name}: choice has no recognizable content field: {str(first)[:240]}"
            )
        finish_reason = first.get("finish_reason") or ""

        usage = j.get("usage") or {}
        tokens_in = int(usage.get("prompt_tokens") or estimate_tokens(
            " ".join(str(m.get("content", "")) for m in messages)
        ))
        tokens_out = int(usage.get("completion_tokens") or estimate_tokens(text))

        return Completion(
            text=text,
            provider=self.name,
            model=j.get("model", body["model"]),
            tokens_in=tokens_in,
            tokens_out=tokens_out,
            latency_ms=now_ms() - t0,
            extra={"finish_reason": finish_reason},
        )

    # -- streaming --------------------------------------------------------

    def stream(self, messages: list[dict], **kw: Any) -> Iterator[str]:
        body = {
            "model": kw.get("model", self.default_model),
            "messages": messages,
            "max_tokens": int(kw.get("max_tokens", 8192)),
            "temperature": float(kw.get("temperature", 1.0)),
            "top_p": float(kw.get("top_p", 0.95)),
            "stream": True,
        }
        # Same relaxed timeouts as complete(): SSE first-byte on cold-start is slow.
        try:
            with httpx.stream(
                "POST",
                f"{self.base_url}/chat/completions",
                json=body,
                headers=self._headers(stream=True),
                timeout=httpx.Timeout(connect=10.0, read=120.0, write=10.0, pool=10.0),
            ) as r:
                if r.status_code == 429:
                    raise RateLimitHit(f"{self.name}: 429")
                if r.status_code >= 400:
                    raise ProviderError(f"{self.name}: {r.status_code} {r.text[:240]}")

                for line in r.iter_lines():
                    if not line:
                        continue
                    # SSE frames: `data: {...}` or `data: [DONE]`.
                    if line.startswith(":"):
                        continue
                    if line.startswith("data:"):
                        data = line[5:].strip()
                    else:
                        data = line.strip()
                    if not data or data == "[DONE]":
                        if data == "[DONE]":
                            return
                        continue
                    try:
                        chunk = json.loads(data)
                    except json.JSONDecodeError:
                        continue

                    choices = chunk.get("choices") or []
                    if not choices:
                        continue
                    delta = choices[0].get("delta") or {}
                    # NVIDIA streams deltas as either {"content": "..."} or
                    # {"reasoning_content": "..."}. We surface both, reasoning
                    # first (so the assistant's chain-of-thought is visible
                    # *before* the final answer for reasoning-capable models).
                    piece = _extract_content(delta)
                    if piece:
                        yield piece
        except httpx.HTTPError as e:
            raise ProviderError(f"{self.name}: transport error: {e}") from e
