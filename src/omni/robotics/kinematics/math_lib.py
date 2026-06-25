"""MathLib — small, dependency-free subset of Modern Robotics.

Covers FK, IK (Newton-Raphson), Jacobian, joint trajectory, and a couple of
SE(3) primitives. The naming is intentionally consistent with the
`modern_robotics` package so swapping in the real library later is a
one-line import change.
"""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import yaml

from omni.config import DATA_DIR


def _import_arm(arm: str) -> tuple[np.ndarray, np.ndarray, list[float], list[float]]:
    path = Path(DATA_DIR) / "robots" / f"{arm}.yaml"
    if not path.exists():
        raise FileNotFoundError(f"robot model not found: {path}")
    doc = yaml.safe_load(path.read_text(encoding="utf-8"))
    M_raw = doc["M"]["data"]
    Blist_raw = doc["Blist"]["data"]
    M = np.array(M_raw, dtype=float)
    Blist = np.array(Blist_raw, dtype=float).T  # columns are the screws
    limits_min = doc.get("limits", {}).get("theta_min", [-np.pi] * Blist.shape[1])
    limits_max = doc.get("limits", {}).get("theta_max", [np.pi] * Blist.shape[1])
    return M, Blist, list(limits_min), list(limits_max)


def _se3_exp(omega: np.ndarray, v: np.ndarray, theta: float) -> np.ndarray:
    """Exponential map of a screw (omega, v) by angle theta → 4x4 SE(3)."""
    omega = np.asarray(omega, dtype=float).reshape(3)
    v = np.asarray(v, dtype=float).reshape(3)
    T = np.eye(4)
    T[:3, :3] = _so3_exp(omega, theta)
    if abs(np.linalg.norm(omega)) < 1e-9:
        T[:3, 3] = v * theta
    else:
        T[:3, 3] = (_so3_exp(omega, theta) - np.eye(3)) @ (np.cross(omega, v)) + omega * (omega @ v) * theta
    return T


def _so3_exp(omega: np.ndarray, theta: float) -> np.ndarray:
    omega = np.asarray(omega, dtype=float).reshape(3)
    if np.linalg.norm(omega) < 1e-9:
        return np.eye(3)
    omega = omega / np.linalg.norm(omega)
    K = np.array([[0, -omega[2], omega[1]],
                  [omega[2], 0, -omega[0]],
                  [-omega[1], omega[0], 0]])
    return np.eye(3) + math.sin(theta) * K + (1 - math.cos(theta)) * (K @ K)


def _fk_body(M: np.ndarray, Blist: np.ndarray, thetalist: np.ndarray) -> np.ndarray:
    """Body-frame forward kinematics."""
    T = M.copy()
    for i, theta in enumerate(reversed(thetalist)):
        omega = Blist[:3, Blist.shape[1] - 1 - i]
        v = Blist[3:, Blist.shape[1] - 1 - i]
        T = _se3_exp(omega, v, theta) @ T
    return T


def _jacobian_body(Blist: np.ndarray, thetalist: np.ndarray) -> np.ndarray:
    n = Blist.shape[1]
    J = np.zeros((6, n))
    T = np.eye(4)
    for i in range(n):
        J[:, i] = _adjoint(T) @ Blist[:, i]
        omega = Blist[:3, i]
        v = Blist[3:, i]
        T = T @ _se3_exp(omega, v, thetalist[i])
    return J


def _adjoint(T: np.ndarray) -> np.ndarray:
    R = T[:3, :3]; p = T[:3, 3]
    Ad = np.zeros((6, 6))
    Ad[:3, :3] = R
    Ad[3:, 3:] = R
    Ad[3:, :3] = _skew(p) @ R
    return Ad


def _skew(v: np.ndarray) -> np.ndarray:
    v = np.asarray(v).reshape(3)
    return np.array([[0, -v[2], v[1]],
                     [v[2], 0, -v[0]],
                     [-v[1], v[0], 0]])


def _ik_body(Blist, M, T_goal, thetalist0, eomg=1e-3, ev=1e-3, max_iter=200) -> tuple[np.ndarray, bool]:
    """Newton-Raphson IK in the body frame (modern_robotics.IKinBody signature)."""
    thetalist = np.array(thetalist0, dtype=float).copy()
    for _ in range(max_iter):
        T = _fk_body(M, Blist, thetalist)
        T_err = np.linalg.inv(T) @ T_goal
        Vb = _matrix_log6(T_err)
        if np.linalg.norm(Vb[:3]) < eomg and np.linalg.norm(Vb[3:]) < ev:
            return thetalist, True
        Jb = _jacobian_body(Blist, thetalist)
        try:
            delta = np.linalg.pinv(Jb) @ Vb
        except np.linalg.LinAlgError:
            return thetalist, False
        thetalist = thetalist + delta
    return thetalist, False


def _matrix_log6(T: np.ndarray) -> np.ndarray:
    """Logarithm of an SE(3) matrix → 6-vector (omega, v)."""
    R = T[:3, :3]; p = T[:3, 3]
    cos_theta = (np.trace(R) - 1) / 2
    cos_theta = max(-1.0, min(1.0, cos_theta))
    theta = math.acos(cos_theta)
    if abs(theta) < 1e-9:
        return np.r_[np.zeros(3), p]
    omega_hat = (R - R.T) / (2 * math.sin(theta))
    omega = np.array([omega_hat[2, 1], omega_hat[0, 2], omega_hat[1, 0]])
    G_inv = (np.eye(3) - R) @ _skew(omega) / theta + omega @ omega[:, None] * theta / (2 * math.sin(theta))
    v = np.linalg.solve(G_inv, p) if abs(theta) > 1e-3 else p / theta
    return np.r_[omega * theta, v]


class MathLib:
    """Wraps the per-arm data + a few kinematic operations."""

    def __init__(self, arm: str) -> None:
        self.M, self.Blist, self.limits_min, self.limits_max = _import_arm(arm)
        self.arm = arm

    def fk(self, thetalist) -> np.ndarray:
        return _fk_body(self.M, self.Blist, np.asarray(thetalist, dtype=float))

    def jacobian(self, thetalist) -> np.ndarray:
        return _jacobian_body(self.Blist, np.asarray(thetalist, dtype=float))

    def ik(self, T_goal, thetalist0) -> tuple[np.ndarray, bool]:
        return _ik_body(self.Blist, self.M, np.asarray(T_goal, dtype=float),
                        thetalist0=np.asarray(thetalist0, dtype=float))

    def joint_trajectory(self, start, end, Tf, N, method: int = 5):
        method = int(method)
        s = np.asarray(start, dtype=float); e = np.asarray(end, dtype=float)
        ts = np.linspace(0.0, float(Tf), int(N))
        out = np.zeros((int(N), s.size))
        for i, t in enumerate(ts):
            tau = t / float(Tf)
            if method == 5:
                s_t = 10 * tau ** 3 - 15 * tau ** 4 + 6 * tau ** 5
            else:
                s_t = 3 * tau ** 2 - 2 * tau ** 3
            out[i] = s + (e - s) * s_t
        return out

    def translation_target(self, x: float, y: float, z: float) -> np.ndarray:
        T = np.eye(4)
        T[0, 3] = x; T[1, 3] = y; T[2, 3] = z
        return T
