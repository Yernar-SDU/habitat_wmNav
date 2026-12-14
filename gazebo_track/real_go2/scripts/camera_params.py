#!/usr/bin/env python3
"""Read the RealSense colour camera_info once and print the shell exports the planner and perception scripts need:
CX CY FX FY (planner launch args) and HFOV (degrees, for ApexNav's perception node), plus CAM_H if given.
  python3 camera_params.py [camera_height_m] > camera.env     (inside the container, robot stack running)"""
import math
import sys

import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import CameraInfo


def main():
    rclpy.init(); n = Node("go2_camera_params"); got = []
    n.create_subscription(CameraInfo, "/go2/camera/color/camera_info", lambda m: got.append(m), qos_profile_sensor_data)
    while not got and rclpy.ok():
        rclpy.spin_once(n, timeout_sec=0.5)
    m = got[0]; fx, fy, cx, cy = m.k[0], m.k[4], m.k[2], m.k[5]
    if (m.width, m.height) != (640, 480):
        print(f"# WARNING: {m.width}x{m.height}; ApexNav needs 640x480", file=sys.stderr)
    print(f"export CX={cx:.3f} CY={cy:.3f} FX={fx:.3f} FY={fy:.3f} HFOV={math.degrees(2 * math.atan(m.width / (2 * fx))):.2f}")
    if len(sys.argv) > 1:
        print(f"export CAM_H={float(sys.argv[1]):.3f}")
    n.destroy_node(); rclpy.shutdown()


if __name__ == "__main__":
    main()
