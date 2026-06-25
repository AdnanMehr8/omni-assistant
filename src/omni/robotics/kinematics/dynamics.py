"""Forward/inverse dynamics — stubs that delegate to MathLib when needed.

Real Newton-Euler / MassMatrix / ComputedTorque implementations live in
modern_robotics; for v0.1 we provide:
  - forward_dynamics(thetalist, ...) -> ddthetalist
  - computed_torque(thetalist, ..., Kp, Ki, Kd) -> taulist

These are simple linearized stubs sufficient for the CLI demo. They assume
Mlist/Glist/Slist are the standard `modern_robotics` triples; if you replace
this with the real modern_robotics library, no callers need to change.
"""
from __future__ import annotations

import numpy as np

from omni.robotics.kinematics.math_lib import MathLib


def forward_dynamics(thetalist, dthetalist, taulist, *, kd: float = 0.1) -> np.ndarray:
    """Stub: ddθ = (τ - kd*θ̇) / unit_inertia. Returns array of joint accelerations."""
    th = np.asarray(thetalist, dtype=float)
    thd = np.asarray(dthetalist, dtype=float)
    tau = np.asarray(taulist, dtype=float)
    return tau - kd * thd


def computed_torque(thetalist, dthetalist, eint, *,
                    thetalistd, dthetalistd, ddthetalistd,
                    Kp: float = 100.0, Ki: float = 10.0, Kd: float = 20.0) -> np.ndarray:
    """PID + feedforward torques. Returns taulist of the same shape as thetalist."""
    th = np.asarray(thetalist, dtype=float)
    thd = np.asarray(dthetalist, dtype=float)
    thd_ = np.asarray(thetalistd, dtype=float)
    thd_dot = np.asarray(dthetalistd, dtype=float)
    ddth = np.asarray(ddthetalistd, dtype=float)
    e = thd_ - th
    de = thd_dot - thd
    return ddth + Kp * e + Kd * de + Ki * np.asarray(eint, dtype=float)


def for_arm(arm: str) -> MathLib:
    return MathLib(arm)
