"""NL command parser — MissionPlan construction.

In v0.1 the parser is a deterministic heuristic (regex-based). When
`OMNI_LIVE=1`, callers can swap in an LLM-based parser; the interface
(`CommandParser.parse(text) -> MissionPlan`) is the contract.
"""
from __future__ import annotations

import re
from typing import Literal

from pydantic import BaseModel, Field


SubtaskType = Literal["NavigateTo", "Manipulate", "Wait", "Speak"]


class Subtask(BaseModel):
    type: SubtaskType
    target: str | None = None
    action: str | None = None
    notes: str = ""


class MissionPlan(BaseModel):
    raw: str
    subtasks: list[Subtask] = Field(default_factory=list)
    confidence: float = 0.0
    needs_clarification: bool = False
    clarification: str = ""

    def model_dump_json(self, indent: int | None = None) -> str:
        import json
        return json.dumps(self.model_dump(), indent=indent)


_GOTO = re.compile(r"\b(go to|navigate to|move to|head to|walk to|drive to)\b\s+(?:the\s+)?(?P<loc>[\w\-' ]+?)(?:\s+(?:and|to)\b|$)", re.I)
_FIND = re.compile(r"\b(?:find|locate|spot)\b\s+(?:the\s+)?(?P<obj>[\w\-' ]+?)(?:\s+(?:and|on|in)\b|$)", re.I)
_GRAB = re.compile(r"\b(?:pick up|grab|take|fetch|get)\b\s+(?:the\s+)?(?P<obj>[\w\-' ]+?)(?:\s+(?:and|on|in|from)\b|$)", re.I)


def parse(text: str) -> MissionPlan:
    plan = MissionPlan(raw=text, confidence=0.0)
    text = (text or "").strip()
    if not text:
        plan.needs_clarification = True
        plan.clarification = "empty command"
        return plan

    # Try each pattern; if matched, add a subtask.
    score = 0.0
    if m := _GOTO.search(text):
        loc = m.group("loc").strip().rstrip(",.")
        plan.subtasks.append(Subtask(type="NavigateTo", target=loc, notes="from regex 'go to'"))
        score += 0.4
    if m := _GRAB.search(text):
        obj = m.group("obj").strip().rstrip(",.")
        plan.subtasks.append(Subtask(type="Manipulate", target=obj, action="pick_up",
                                     notes="from regex 'pick up'"))
        score += 0.4
    elif m := _FIND.search(text):
        obj = m.group("obj").strip().rstrip(",.")
        plan.subtasks.append(Subtask(type="Manipulate", target=obj, action="find",
                                     notes="from regex 'find'"))
        score += 0.3

    if not plan.subtasks:
        plan.needs_clarification = True
        plan.clarification = "no recognized verb (try 'go to X', 'find Y', 'pick up Y')"
        plan.confidence = 0.0
        return plan
    plan.confidence = min(1.0, score + 0.2)
    return plan


class CommandParser:
    def parse(self, text: str) -> MissionPlan:
        return parse(text)
