"""Local planner: Dynamic Window Approach (DWA) — deterministic stub.

Computes (v, omega) toward a goal position with a simple dynamic-window
heuristic. Full DWA is a 30-line search; this implementation is the minimum
that returns a sensible command and is testable without the PythonRobotics
external dependency.
"""
from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass
class DwaConfig:
    max_v: float = 0.5       # m/s
    max_omega: float = 1.0   # rad/s
    dt: float = 0.1


def dwa_control(state: tuple[float, float, float],
                goal: tuple[float, float],
                obstacles: list[tuple[float, float]] | None = None,
                cfg: DwaConfig | None = None) -> tuple[float, float]:
    """Return (v, omega) for the differential-drive base.

    `state = (x, y, theta)`. Simple P-controller: drive forward at max_v,
    steer proportionally to heading error.
    """
    cfg = cfg or DwaConfig()
    x, y, theta = state
    gx, gy = goal
    dx, dy = gx - x, gy - y
    dist = math.hypot(dx, dy)
    if dist < 0.05:
        return 0.0, 0.0
    desired_heading = math.atan2(dy, dx)
    heading_err = math.atan2(math.sin(desired_heading - theta),
                             math.cos(desired_heading - theta))
    v = cfg.max_v * min(1.0, dist / 1.0)
    omega = max(-cfg.max_omega, min(cfg.max_omega, 1.5 * heading_err))
    # Obstacle avoidance: if an obstacle is in front, slow down and turn.
    if obstacles:
        for ox, oy in obstacles:
            if math.hypot(ox - x, oy - y) < 0.5:
                v *= 0.2
                omega = max(-cfg.max_omega, min(cfg.max_omega, omega + 0.5))
                break
    return v, omega
