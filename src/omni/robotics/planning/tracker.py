"""Tracker: Move-to-Pose / Pure Pursuit — deterministic stub.

`move_to_pose(state, goal) -> (v, omega)` with P-controller gains.
"""
from __future__ import annotations

import math


def move_to_pose(state: tuple[float, float, float],
                 goal: tuple[float, float, float],
                 kp_rho: float = 0.5, kp_alpha: float = 1.5, kp_beta: float = -0.2,
                 max_v: float = 0.5, max_omega: float = 1.0) -> tuple[float, float]:
    """Standard move-to-pose controller (Park & Kuipers / Siciliano)."""
    x, y, theta = state
    gx, gy, gtheta = goal
    dx, dy = gx - x, gy - y
    rho = math.hypot(dx, dy)
    alpha = math.atan2(dy, dx) - theta
    alpha = math.atan2(math.sin(alpha), math.cos(alpha))
    beta = gtheta - theta - alpha
    beta = math.atan2(math.sin(beta), math.cos(beta))
    v = kp_rho * rho
    v = max(-max_v, min(max_v, v))
    omega = kp_alpha * alpha + kp_beta * beta
    omega = max(-max_omega, min(max_omega, omega))
    return v, omega
