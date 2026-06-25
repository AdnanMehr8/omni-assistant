"""MockProvider — deterministic provider that runs end-to-end with zero config.

This is OMNI's default execution backend. The MockProvider:
  - Returns the same response for the same input (seeded by message hash).
  - Logs the *routing decision* — which real provider WOULD have been called
    and why — so developers can verify the router's behavior without keys.
  - Streams in chunks.
  - Emits a stable 384-dim pseudo-embedding (matches sentence-transformers default).

It exists so the entire system is testable + demoable from a fresh clone.
"""
from __future__ import annotations

from typing import Any, Iterator

from omni.providers.base import (
    Completion,
    ProviderBase,
    estimate_tokens,
    hash_messages,
    now_ms,
)


# Library of canned responses keyed by simple regex/keyword. Order matters.
_CANNED = [
    (r"\breentranc", "Reentrancy happens when a contract's external call (e.g. .call.value) "
                     "happens before the contract's state update, allowing the callee to "
                     "re-enter the caller and drain funds. The fix is the checks-effects-"
                     "interactions pattern + a reentrancy guard modifier."),
    (r"\bflashloan|flash loan", "A flash loan is uncollateralized lending within a single "
                                 "transaction. Attackers chain them with price manipulation "
                                 "or reentrancy. DeFiHackLabs catalogs 80+ flash-loan exploits."),
    (r"\bimpermanent|iloss",   "Impermanent loss is the divergence between HODL-ing two tokens "
                                "and providing them as liquidity. Worst at 50/50 weight and large "
                                "price moves. Use `omni defi iloss <ratio>` to compute it."),
    (r"\bcamelcase|naming",    "JS convention: camelCase for variables/functions, PascalCase for "
                                "classes/components, UPPER_SNAKE for constants. (memory recall)"),
    (r"\bkitchen",             "Got it: kitchen is a known location. I'd plan a NavigateTo(kitchen) "
                                "subtask, then if you specified an object, a Manipulate() subtask. "
                                "(robotics parser)"),
    (r"\bhello\b|\bhi\b",      "Hi! I'm running on the MockProvider. Set OMNI_LIVE=1 + a provider "
                                "API key to use real models. Try `omni crypto exploits` or "
                                "`omni robot run 'go to the kitchen' --sim`."),
    (r".*",                    "I'm OMNI-ASSISTANT (mock mode). I answered your message; "
                                "for real LLM responses set OMNI_LIVE=1 + a key."),
]


def _pick_canned(text: str) -> str:
    import re
    for pat, reply in _CANNED:
        if re.search(pat, text, re.IGNORECASE):
            return reply
    return _CANNED[-1][1]


class MockProvider(ProviderBase):
    name = "mock"
    display_name = "Mock Provider"
    base_url = "<no-network>"
    env_key = None  # always available
    capabilities = {
        "text", "code", "reasoning", "vision", "video", "audio",
        "image_gen", "video_gen", "embeddings", "long_context",
    }
    rate_limit_per_min = 10000
    default_model = "mock-1"

    def is_configured(self) -> bool:
        return True

    def complete(self, messages: list[dict], **kw: Any) -> Completion:
        t0 = now_ms()
        last_user = next(
            (m for m in reversed(messages) if m.get("role") == "user"),
            {"content": ""},
        )
        user_text = last_user.get("content", "")
        reply = _pick_canned(user_text)

        routing_decision = {
            "would_call": kw.get("would_call", "groq"),
            "reason":     kw.get("reason", "mock default; no live provider selected"),
            "estimated_latency_ms": 150,
            "task_complexity": kw.get("task_complexity", "low"),
            "modality": kw.get("modality", "text"),
        }
        c = Completion(
            text=reply,
            provider=self.name,
            model=self.default_model,
            tokens_in=estimate_tokens(user_text),
            tokens_out=estimate_tokens(reply),
            routing_decision=routing_decision,
            latency_ms=now_ms() - t0,
            extra={"deterministic_seed": hash_messages(messages)},
        )
        return c

    def stream(self, messages: list[dict], **kw: Any) -> Iterator[str]:
        # Yield in 3 chunks, ending with the full text.
        c = self.complete(messages, **kw)
        text = c.text
        third = max(1, len(text) // 3)
        yield text[:third]
        yield text[third:third * 2]
        yield text[third * 2:]
