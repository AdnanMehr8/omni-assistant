"""Translator — normalize request/response between OpenAI / Anthropic / Gemini.

In v0.1 we use OpenAI-style messages everywhere and only translate OUT to
each provider's actual format (Gemini `contents`, etc.). The provider adapters
do the translation in their `complete()` methods.

This module is a placeholder for cross-provider format work (Anthropic API,
Cohere, etc.) and a place to centralize helper conversions.
"""
from __future__ import annotations

from typing import Any


def to_openai(messages: list[dict]) -> list[dict]:
    """Ensure each message has 'role' and 'content' (no-op for OpenAI-style input)."""
    out: list[dict] = []
    for m in messages:
        out.append({"role": m.get("role", "user"), "content": m.get("content", "")})
    return out


def to_gemini(messages: list[dict]) -> list[dict]:
    """OpenAI messages → Gemini `contents` shape."""
    out: list[dict] = []
    for m in messages:
        out.append({
            "role": "model" if m.get("role") == "assistant" else "user",
            "parts": [{"text": m.get("content", "")}],
        })
    return out


def to_anthropic(messages: list[dict]) -> list[dict]:
    """OpenAI messages → Anthropic messages shape (system extracted separately).

    Anthropic requires the first system message to be passed as `system`,
    not in `messages`. This helper returns (system, messages).
    """
    system = ""
    out: list[dict] = []
    for m in messages:
        if m.get("role") == "system":
            system += m.get("content", "") + "\n"
        else:
            out.append({"role": m.get("role", "user"), "content": m.get("content", "")})
    return system.strip(), out
