"""Minimal EKF pose-fusion stub (PythonRobotics signature)."""
from __future__ import annotations

import math

import numpy as np


class EKF:
    """Extended Kalman Filter for 2D differential-drive pose fusion.

    State: [x, y, theta]. Controls: [v, omega]. Sensors: GPS-like (x, y) or
    landmark bearings.
    """

    def __init__(self, dt: float = 0.1) -> None:
        self.dt = dt
        self.x = np.zeros(3)        # pose
        self.P = np.eye(3) * 0.1    # covariance
        self.Q = np.diag([0.05, 0.05, math.radians(2.0)]) ** 2
        self.R_gps = np.diag([1.0, 1.0]) ** 2

    def predict(self, u):
        """u = (v, omega) — predict one step."""
        v, w = u
        x, y, t = self.x
        if abs(w) < 1e-6:
            x_new = x + v * self.dt * math.cos(t)
            y_new = y + v * self.dt * math.sin(t)
        else:
            x_new = x + v / w * (math.sin(t + w * self.dt) - math.sin(t))
            y_new = y + v / w * (math.cos(t) - math.cos(t + w * self.dt))
        t_new = t + w * self.dt
        self.x = np.array([x_new, y_new, t_new])
        # Jacobian
        F = np.eye(3)
        if abs(w) < 1e-6:
            F[0, 2] = -v * self.dt * math.sin(t)
            F[1, 2] = v * self.dt * math.cos(t)
        else:
            F[0, 2] = v / w * (math.cos(t + w * self.dt) - math.cos(t))
            F[1, 2] = v / w * (math.sin(t + w * self.dt) - math.sin(t))
        self.P = F @ self.P @ F.T + self.Q
        return self.x

    def update_gps(self, z):
        """z = (x, y) — GPS update."""
        H = np.array([[1, 0, 0], [0, 1, 0]])
        y = z - H @ self.x
        S = H @ self.P @ H.T + self.R_gps
        K = self.P @ H.T @ np.linalg.inv(S)
        self.x = self.x + K @ y
        self.P = (np.eye(3) - K @ H) @ self.P
        return self.x
