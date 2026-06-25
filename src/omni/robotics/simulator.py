"""2D simulator backend for the robotics control center (no ROS, no GPU).

Used by `omni robot run --sim`. The simulator is intentionally simple:
  - a `World` (occupancy grid)
  - a base pose (x, y, theta) updated by the tracker
  - a list of waypoints produced by the global planner
The simulator's main entry is `step(world, base_state, waypoint) -> new_state`.
"""
from __future__ import annotations

import math

from omni.robotics.planning.tracker import move_to_pose


def step(world, base: tuple[float, float, float], waypoint: tuple[float, float]) -> tuple[float, float, float]:
    """Move one tick toward a waypoint. Returns new (x, y, theta)."""
    v, omega = move_to_pose(base, (waypoint[0], waypoint[1], base[2]))
    x, y, theta = base
    x += v * math.cos(theta) * 0.1
    y += v * math.sin(theta) * 0.1
    theta += omega * 0.1
    return (x, y, theta)
