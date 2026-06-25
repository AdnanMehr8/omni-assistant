"""Observation taxonomy (ported from claude-mem `code.json`).

Used by future structured-memory features (task type, observation concept, etc.).
For v0.1 this is a reference enum; not yet enforced in the store.
"""
from __future__ import annotations

from enum import Enum


class ObservationType(str, Enum):
    bugfix = "bugfix"
    feature = "feature"
    refactor = "refactor"
    change = "change"
    discovery = "discovery"
    decision = "decision"
    security_alert = "security_alert"
    security_note = "security_note"


class ObservationConcept(str, Enum):
    how_it_works = "how-it-works"
    why_it_exists = "why-it-exists"
    what_changed = "what-changed"
    problem_solution = "problem-solution"
    gotcha = "gotcha"
    pattern = "pattern"
    trade_off = "trade-off"
