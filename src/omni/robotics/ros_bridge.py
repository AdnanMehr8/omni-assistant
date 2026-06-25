"""OMNI ROS2 bridge — feature-flagged by `OMNI_ROS=1`.

If ROS2 / rclpy is not available, this module exposes a graceful-disabled
`status()` and a `RosBridge` stub that raises `RosNotAvailable` on use.
"""
from __future__ import annotations

import os


class RosNotAvailable(RuntimeError):
    """Raised when OMNI_ROS=1 but ROS2 bindings are not installed."""


def status() -> str:
    enabled = os.environ.get("OMNI_ROS", "0").lower() in ("1", "true", "yes")
    if not enabled:
        return "ROS: disabled (set OMNI_ROS=1 to enable)"
    try:
        import rclpy  # type: ignore
    except Exception as e:
        return f"ROS: requested (OMNI_ROS=1) but rclpy not importable: {e}"
    return f"ROS: enabled, rclpy {rclpy.__version__ if hasattr(rclpy, '__version__') else 'available'}"


def publish_cmd_vel(v: float, omega: float) -> None:
    """Publish a Twist to /cmd_vel. Requires OMNI_ROS=1 + rclpy."""
    if os.environ.get("OMNI_ROS", "0") not in ("1", "true", "yes"):
        raise RosNotAvailable("set OMNI_ROS=1 to enable")
    try:
        import rclpy  # type: ignore
        from geometry_msgs.msg import Twist  # type: ignore
    except Exception as e:
        raise RosNotAvailable(f"rclpy/geometry_msgs unavailable: {e}") from e
    if not rclpy.ok():
        rclpy.init()
    node = rclpy.create_node("omni_robot")
    pub = node.create_publisher(Twist, "/cmd_vel", 10)
    msg = Twist()
    msg.linear.x = float(v)
    msg.angular.z = float(omega)
    pub.publish(msg)
    node.destroy_node()


class RosBridge:
    """Minimal ROS2 publisher/subscriber wrapper (stub)."""

    def __init__(self, node_name: str = "omni_robot") -> None:
        self.node_name = node_name
        self._node = None
        if os.environ.get("OMNI_ROS", "0") not in ("1", "true", "yes"):
            raise RosNotAvailable("set OMNI_ROS=1 to enable ROS2 bridge")
        try:
            import rclpy  # type: ignore
        except Exception as e:
            raise RosNotAvailable(f"rclpy unavailable: {e}") from e
        if not rclpy.ok():
            rclpy.init()
        self._node = rclpy.create_node(node_name)

    def publish_cmd_vel(self, v: float, omega: float) -> None:
        if self._node is None:
            raise RosNotAvailable("node not initialized")
        from geometry_msgs.msg import Twist  # type: ignore
        msg = Twist()
        msg.linear.x = float(v); msg.angular.z = float(omega)
        self._node.create_publisher(Twist, "/cmd_vel", 10).publish(msg)

    def shutdown(self) -> None:
        if self._node is not None:
            self._node.destroy_node()
