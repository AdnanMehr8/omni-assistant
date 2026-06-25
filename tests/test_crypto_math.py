"""Sprint 1.8: crypto math endpoints — deterministic, no LLM round-trip."""
from __future__ import annotations

from omni.tools.crypto.primitives import recommend
from omni.tools.crypto.token_safety import score_token


def test_token_safety_all_clean_is_safe():
    r = score_token({
        "mint_authority": None,
        "freeze_authority": None,
        "lp_burned": True,
        "supply_locked": True,
    })
    assert r["band"] == "safe"
    assert r["score"] == 100
    assert all(c["passed"] for c in r["checks"].values())


def test_token_safety_active_mint_is_risky():
    r = score_token({
        "mint_authority": "0xdead",
        "freeze_authority": None,
        "lp_burned": True,
        "supply_locked": True,
    })
    assert r["band"] == "risky"
    assert not r["checks"]["mint_authority_renounced"]["passed"]


def test_primitives_recommend_known_task():
    recs = recommend("password storage")
    names = {p.name for p in recs}
    assert "Argon2" in names


def test_primitives_recommend_pqc():
    recs = recommend("post-quantum encryption")
    # Recommender should surface at least one PQC primitive.
    assert any(p.category == "pqc" for p in recs)
