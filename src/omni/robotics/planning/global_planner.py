"""Global planner: A* / D* Lite via the world module.

Thin adapter: just re-exports `plan_path` and adds a CLI-friendly wrapper.
"""
from __future__ import annotations

from omni.robotics.world import World, plan_path as _plan_path


def plan(algo: str, start: tuple[float, float], goal: tuple[float, float],
         world: World | None = None) -> list[tuple[int, int]]:
    return _plan_path(algo, start, goal, world)
