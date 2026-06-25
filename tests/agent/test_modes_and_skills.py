"""Tests for omni.agent.modes and omni.agent.skills."""
from __future__ import annotations


def test_list_modes():
    from omni.agent import modes
    keys = {m.key for m in modes.list_modes()}
    assert {"default", "execute", "plan", "pair_programming"}.issubset(keys)


def test_get_unknown_falls_back_to_default():
    from omni.agent import modes
    m = modes.get("nope")
    assert m.key == "default"


def test_list_builtin_skills():
    from omni.agent import skills
    items = skills.list_skills()
    names = {s.name for s in items}
    assert {"code_review", "refactor", "explain", "write_tests", "security_audit", "commit"}.issubset(names)


def test_get_builtin_skill():
    from omni.agent import skills
    s = skills.get("code_review")
    assert s is not None
    assert "review" in s.body.lower()
    assert s.source == "builtin"
