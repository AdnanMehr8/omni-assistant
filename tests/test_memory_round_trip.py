"""Sprint 1.9: persistence + message_id round-trip via ContinuousLearning.

The /v1/chat endpoint and the /ws streaming handler both call
`learn_from_interaction` and surface the resulting `content_hash` as
`message_id`. /feedback should then be able to flip the row to
`feedback=positive` and a subsequent search should rank it higher.
"""
from __future__ import annotations

from omni.memory.search import SearchOrchestrator
from omni.memory.store import ContinuousLearning


def test_learn_then_feedback_round_trip(tmp_omni_home):
    cl = ContinuousLearning(db_path=tmp_omni_home / "omni.db", chroma_path=None)
    obs = cl.learn_from_interaction(
        "What is reentrancy?",
        "A reentrancy attack re-enters a function before the previous invocation has completed.",
        provider_used="mock",
        user_feedback="none",
        task_type="crypto_audit",
    )
    assert obs is not None
    assert obs.content_hash and len(obs.content_hash) == 16
    # Flip feedback to positive.
    assert cl.update_feedback(obs.content_hash, "positive") is True
    # The orchestrator should now rank this observation.
    so = SearchOrchestrator(cl)
    results = so.search("reentrancy", k=5)
    assert any(r["content_hash"] == obs.content_hash for r in results)


def test_negative_feedback_excluded_from_enhance(tmp_omni_home):
    """Sprint 1.10: enhance_prompt() injects <memory>...</memory> only for
    positive observations; negative or 'none' feedback rows are skipped so
    they don't pollute the LLM context window."""
    cl = ContinuousLearning(db_path=tmp_omni_home / "omni.db", chroma_path=None)
    # Curator requires len(response) >= 12 (or positive feedback) to
    # persist. Use a substantive negative-feedback row.
    obs = cl.learn_from_interaction(
        "What is the safe way to handle private keys in JavaScript?",
        "Storing private keys in localStorage is unsafe and should be avoided.",
        "mock", "negative", "general",
    )
    assert obs is not None
    so = SearchOrchestrator(cl)
    enhanced = so.enhance_prompt("private keys localStorage safety")
    # Negative feedback should NOT be injected into <memory> blocks.
    assert "<memory>" not in enhanced
