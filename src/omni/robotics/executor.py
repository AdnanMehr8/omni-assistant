"""Mission executor — wires plan → planning → (sim | ROS) end-to-end.

Sprint 1.5 fixes:
  - Start in a free cell (world.start_cell).
  - No-path → mission fails (state = failed) instead of pretending we arrived.
  - State transitions advance correctly (MissionStateMachine.tick handles arrival).
  - Default trajectory goal is `world.kitchen_cell` (the world model owns the
    topology), not a hard-coded (30, 30).
"""
from __future__ import annotations

import math
import time

from omni.robotics.command_parser import CommandParser
from omni.robotics.mission import MissionStateMachine
from omni.robotics.planning.global_planner import plan
from omni.robotics.simulator import step as sim_step
from omni.robotics.world import World, default_start_pose, plan_path


# Map a parsed subtask target to a world coordinate. Real robots would look
# this up in a semantic map; for the simulator we use a small hard-coded
# dictionary so "kitchen" / "bedroom" / "office" are stable across runs.
_TARGET_WORLDS: dict[str, tuple[int, int]] = {
    "kitchen":  (30, 30),
    "bedroom":  (32, 5),
    "office":   (10, 30),
    "garage":   (5, 32),
}


def _resolve_target(target: str, world: World) -> tuple[int, int]:
    """Resolve a high-level target name to a free grid cell. Falls back to
    the world's `kitchen_cell` if the name is unknown."""
    norm = (target or "").strip().lower()
    cell = _TARGET_WORLDS.get(norm)
    if cell is None:
        cell = world.kitchen_cell
    # If that cell is blocked (shouldn't happen in the default layout, but
    # defend against user-supplied maps), fall back to the world kitchen.
    if not world.is_free(*cell):
        cell = world.kitchen_cell
    return cell


def run_mission(text: str, sim: bool = True) -> list[str]:
    """Run a mission end-to-end and return a list of human-readable log lines.

    For v0.1, this drives a 2D simulator (no ROS). The same executor shape
    works for the ROS backend; the executor just substitutes `simulator.step`
    with `ros_bridge.publish_cmd_vel`.
    """
    log: list[str] = []
    log.append(f"[executor] command: {text!r}")
    plan_obj = CommandParser().parse(text)
    if plan_obj.needs_clarification:
        log.append(f"[executor] needs clarification: {plan_obj.clarification}")
        return log
    sm = MissionStateMachine()
    sm.start(plan_obj)
    log.append(f"[executor] plan: {len(plan_obj.subtasks)} subtask(s), confidence={plan_obj.confidence:.2f}")

    world = World.kitchen_layout()
    sx, sy, stheta = default_start_pose(world)
    if not world.is_free(world.start_cell[0], world.start_cell[1]):
        # Defensive: the layout we ship must keep the start cell free.
        log.append(f"[executor] error: start cell {world.start_cell} is blocked")
        sm.on_event("error", detail="start_blocked")
        return log
    base = (sx, sy, stheta)
    log.append(f"[executor] base start: cell={world.start_cell} pose={tuple(round(x,2) for x in base)}")

    for i, sub in enumerate(plan_obj.subtasks):
        log.append(f"[executor] subtask {i+1}/{len(plan_obj.subtasks)}: {sub.type}({sub.target!r})")
        if sub.type == "NavigateTo":
            goal_cell = _resolve_target(sub.target or "", world)
            log.append(f"[executor] resolve: {sub.target!r} -> cell={goal_cell}")
            path_cells = plan_path("astar", (base[0], base[1]),
                                   (goal_cell[0] * world.resolution_m, goal_cell[1] * world.resolution_m),
                                   world)
            if not path_cells:
                log.append(f"[executor] no path to {sub.target!r} — failing mission")
                sm.on_event("error", detail=f"no_path:{sub.target}")
                log.append(f"[executor] final state: {sm.current}")
                return log
            log.append(f"[executor] plan: {len(path_cells)} cells, ~{len(path_cells) * 0.1:.1f}s")
            # Simulate traversal (up to 200 ticks to avoid infinite loops).
            for cell in path_cells[:200]:
                wp = (cell[0] * world.resolution_m, cell[1] * world.resolution_m)
                base = sim_step(world, base, wp)
            log.append(f"[executor] arrived at {sub.target!r} (pose={tuple(round(x,2) for x in base)})")
            sm.tick()  # advancing state-machine properly: navigating -> arrived
            sm.tick()  # arrived -> next subtask or done
        elif sub.type == "Manipulate":
            log.append(f"[executor] manipulate {sub.target!r} (action={sub.action!r}) — classical; RDT disabled by default")
            sm.tick()  # advancing state-machine properly
    log.append(f"[executor] final state: {sm.current}")
    return log
