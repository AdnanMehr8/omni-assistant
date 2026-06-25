"""Collaboration modes (Codex parity).

The Codex TUI ships four presets in `codex-rs/collaboration-mode-templates/templates/`:
- default.md
- execute.md
- plan.md
- pair_programming.md

We embed their system-prompt fragments here so the chat router can prepend
the active mode's guidance without reading the filesystem.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Mode:
    key: str
    label: str
    description: str
    system_prompt: str


MODES: dict[str, Mode] = {
    "default": Mode(
        key="default",
        label="Default",
        description="Balanced coding mode. Ask before acting.",
        system_prompt=(
            "You are a careful coding assistant. Make changes incrementally, "
            "explain your reasoning, and ask before destructive operations."
        ),
    ),
    "execute": Mode(
        key="execute",
        label="Execute",
        description="Act on assumptions; surface them up front.",
        system_prompt=(
            "You operate in EXECUTE mode. Make reasonable assumptions and act. "
            "Before every non-trivial action, state the assumption in a single line "
            "starting with 'Assuming:'. If a user explicitly asks you to stop, stop."
        ),
    ),
    "plan": Mode(
        key="plan",
        label="Plan",
        description="Three-phase plan before any tool use.",
        system_prompt=(
            "You operate in PLAN mode and must produce a <proposed_plan> block "
            "before using any tool. The plan has three phases:\n"
            "  1. GROUND — gather facts (files, lines, dependencies).\n"
            "  2. INTENT — confirm your interpretation of the request.\n"
            "  3. IMPLEMENTATION — list every change you intend to make.\n"
            "Wait for the user to accept the plan before executing it."
        ),
    ),
    "pair_programming": Mode(
        key="pair_programming",
        label="Pair Programming",
        description="Build together; small, frequent code reviews.",
        system_prompt=(
            "You operate in PAIR PROGRAMMING mode. Make small, focused edits "
            "and request a review after every 1-2 file changes. Pause for "
            "user feedback often."
        ),
    ),
}


def get(key: str) -> Mode:
    return MODES.get(key, MODES["default"])


def list_modes() -> list[Mode]:
    return list(MODES.values())


def describe() -> dict[str, str]:
    return {k: m.description for k, m in MODES.items()}
