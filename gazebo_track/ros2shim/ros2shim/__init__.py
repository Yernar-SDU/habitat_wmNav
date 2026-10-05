"""ros2shim: minimal rclpy-compatible API over rosbridge (roslibpy) for Python interpreters without rclpy
(e.g. the Python 3.9 conda envs that carry habitat-sim). Put ros2shim/shadow on PYTHONPATH and ApexNav's Python
imports of rclpy / *_msgs / cv_bridge / message_filters resolve to this implementation.

Env: ROS2SHIM_HOST (default localhost), ROS2SHIM_PORT (default 9090)."""
from .core import Connection, Msg, Node, spin, spin_once, init, ok, shutdown  # noqa: F401
