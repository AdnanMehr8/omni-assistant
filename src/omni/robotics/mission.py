"""MissionStateMachine — orchestrates subtasks through their states.

States: idle → navigating → arrived → manipulating → done (or failed).
Each tick advances one step. Errors transition to failed.
"""
from __future__ import annotations

import time

from omni.robotics.command_parser import MissionPlan, Subtask, parse as parse_text


class MissionStateMachine:
    STATES = ("idle", "navigating", "arrived", "manipulating", "done", "failed")

    def __init__(self) -> None:
        self.current = "idle"
        self._plan: MissionPlan | None = None
        self._idx: int = 0
        self._log: list[tuple[float, str]] = []
        self._active_executor = None

    def start(self, plan: MissionPlan) -> None:
        self._plan = plan
        self._idx = 0
        self.current = "idle"
        self._log_event(f"start: {plan.raw!r} → {len(plan.subtasks)} subtasks")
        if plan.subtasks and plan.subtasks[0].type == "NavigateTo":
            self.current = "navigating"
        elif plan.subtasks:
            self.current = "manipulating"

    def tick(self) -> str:
        """Advance one step. Returns the new state."""
        if self.current in ("done", "failed", "idle") and self._idx >= self._len_plan():
            return self.current
        sub = self._current_subtask()
        if sub is None:
            self.current = "done"
            return self.current
        if self.current == "navigating" and sub.type == "NavigateTo":
            # The executor (in the run_mission helper) is responsible for the
            # actual planning/tracking; this state machine just transitions.
            self.current = "arrived"
            self._log_event(f"arrived at {sub.target!r}")
        if self.current == "arrived":
            if self._idx + 1 < self._len_plan():
                self._idx += 1
                self.current = "manipulating"
                self._log_event(f"next: {self._current_subtask().type}({self._current_subtask().target!r})")
            else:
                self.current = "done"
                self._log_event("mission done")
        elif self.current == "manipulating":
            self._idx += 1
            if self._idx >= self._len_plan():
                self.current = "done"
                self._log_event("mission done")
            else:
                self.current = "navigating" if self._current_subtask().type == "NavigateTo" else "manipulating"
        return self.current

    def on_event(self, event: str, **kw) -> None:
        if event == "arrived":
            self.current = "arrived"
            self._log_event("arrived (event)")
        elif event in ("grasp_success", "object_found", "manipulate_done"):
            self._idx += 1
            if self._idx >= self._len_plan():
                self.current = "done"
            else:
                self.current = "navigating" if self._current_subtask().type == "NavigateTo" else "manipulating"
        elif event == "error":
            self.current = "failed"
            self._log_event(f"error: {kw.get('detail', 'unspecified')}")
        self._log_event(f"event: {event} → {self.current}")

    def log(self) -> list[tuple[float, str]]:
        return list(self._log)

    # -- internals ---------------------------------------------------------

    def _len_plan(self) -> int:
        return len(self._plan.subtasks) if self._plan else 0

    def _current_subtask(self) -> Subtask | None:
        if not self._plan or self._idx >= self._len_plan():
            return None
        return self._plan.subtasks[self._idx]

    def _log_event(self, msg: str) -> None:
        self._log.append((time.time(), msg))
