#!/usr/bin/env python3
"""Front-obstacle check for the real Go2 (real-robot check of the Habitat-to-Gazebo study).

The executor's final contract treats a forward move as blocked when the body is in contact AND makes no progress
(objectnav_evaluator/executor.py, block_mode="progress"). A real robot must never touch anything, so here "contact" is an
L1 LiDAR return in a corridor ahead of the body, closer than stop_distance. go2_driver.py refuses forward motion while it is
set, the forward then stalls, and the executor declares the move blocked and steps back to the pre-action pose.

  python3 proximity.py --ros-args -p stop_distance:=0.30
Subscribes /utlidar/cloud (PointCloud2, lidar frame; the last window_s of clouds are pooled, levelled by the attitude in
/go2/odom). Publishes at 20 Hz /go2/obstacle_ahead (Bool, front corridor), /go2/emergency (Bool, any return in a ring around the
whole body; the driver then stops all motion) and /go2/front_clearance (Float32, m). A cloud older than stale_s sets both flags.
"""
import math
import time

import numpy as np

# L1 mount relative to the Go2 base frame (from ~/quadruped_sdu/deploy/ros2_nav_node.py, the "radar" frame of the Go2 model)
LIDAR_XYZ = (0.28945, 0.0, -0.046825)
LIDAR_RPY = (0.0, 2.8782, 0.0)


def rot_rpy(roll, pitch, yaw):
    cr, sr, cp, sp, cy, sy = math.cos(roll), math.sin(roll), math.cos(pitch), math.sin(pitch), math.cos(yaw), math.sin(yaw)
    return np.array([[cy * cp, cy * sp * sr - sy * cr, cy * sp * cr + sy * sr],
                     [sy * cp, sy * sp * sr + cy * cr, sy * sp * cr - cy * sr],
                     [-sp, cp * sr, cp * cr]])


def to_base(pts_lidar, xyz=LIDAR_XYZ, rpy=LIDAR_RPY):
    """(N, 3) points in the lidar frame -> base frame, p_b = R p_l + t (same convention as quadruped_sdu)."""
    p = np.asarray(pts_lidar, dtype=float).reshape(-1, 3)
    return p @ rot_rpy(*rpy).T + np.asarray(xyz, dtype=float)


def front_clearance(pts_base, front_x=0.35, half_width=0.21, z_min=-0.20, z_max=0.30, max_range=3.0):
    """Free distance (m) ahead of the body's front face: min(x) - front_x over returns with front_x < x <= front_x + max_range,
    |y| <= half_width and z_min <= z <= z_max (base frame; the base is about 0.3 m above the floor when standing, so the
    default band covers obstacles from about 0.1 to 0.6 m above the floor). inf if the corridor is empty."""
    p = np.asarray(pts_base, dtype=float).reshape(-1, 3)
    if p.size == 0:
        return math.inf
    x, y, z = p[:, 0], p[:, 1], p[:, 2]
    keep = (x > front_x) & (x <= front_x + max_range) & (np.abs(y) <= half_width) & (z >= z_min) & (z <= z_max)
    return float(np.min(x[keep]) - front_x) if np.any(keep) else math.inf


def level(pts_base, roll, pitch):
    """Remove the body's roll and pitch (gait sway) so the height band is measured from a level frame (as quadruped_sdu does)."""
    p = np.asarray(pts_base, dtype=float).reshape(-1, 3)
    return p @ rot_rpy(roll, pitch, 0.0).T


def ring_intrusion(pts_level, self_x=0.45, self_y=0.25, margin=0.10, z_min=-0.20, z_max=0.30):
    """True if a return lies in a ring `margin` wide around a generous box around the robot (|x| <= self_x, |y| <= self_y; the box
    itself is ignored because it contains the robot's own legs). Catches the rear or the sides swinging into furniture while
    turning or stepping back, which the front corridor cannot see. The box and margin are tuned on the pilot day: walking in
    open space must never set it."""
    p = np.asarray(pts_level, dtype=float).reshape(-1, 3)
    if p.size == 0:
        return False
    ax, ay, z = np.abs(p[:, 0]), np.abs(p[:, 1]), p[:, 2]
    band = (z >= z_min) & (z <= z_max)
    inside_outer = (ax <= self_x + margin) & (ay <= self_y + margin)
    inside_self = (ax <= self_x) & (ay <= self_y)
    return bool(np.any(band & inside_outer & ~inside_self))


def obstacle_ahead(clearance, stop_distance=0.30, stale=False):
    """True if forward motion must be refused: an obstacle closer than stop_distance, or no recent cloud."""
    return bool(stale or clearance < stop_distance)


def main():
    import rclpy
    from rclpy.node import Node
    from rclpy.qos import qos_profile_sensor_data
    from sensor_msgs.msg import PointCloud2
    from sensor_msgs_py import point_cloud2
    from std_msgs.msg import Bool, Float32
    from nav_msgs.msg import Odometry

    class Proximity(Node):
        def __init__(self):
            super().__init__("go2_proximity")
            for k, v in dict(stop_distance=0.30, front_x=0.35, half_width=0.21, z_min=-0.20, z_max=0.30, stale_s=0.3, window_s=0.4,
                             self_x=0.45, self_y=0.25, margin=0.10, cloud_topic="/utlidar/cloud", odom_topic="/go2/odom").items():
                self.declare_parameter(k, v)
            g = lambda k: self.get_parameter(k).value
            self.stop = float(g("stop_distance")); self.stale_s = float(g("stale_s")); self.window = float(g("window_s"))
            self.geom = dict(front_x=float(g("front_x")), half_width=float(g("half_width")), z_min=float(g("z_min")), z_max=float(g("z_max")))
            self.ring = dict(self_x=float(g("self_x")), self_y=float(g("self_y")), margin=float(g("margin")), z_min=float(g("z_min")), z_max=float(g("z_max")))
            self.buf = []; self.t = -1e9; self.rp = (0.0, 0.0)
            self.create_subscription(PointCloud2, g("cloud_topic"), self.on_cloud, qos_profile_sensor_data)
            self.create_subscription(Odometry, g("odom_topic"), self.on_odom, qos_profile_sensor_data)
            self.pub_flag = self.create_publisher(Bool, "/go2/obstacle_ahead", 10)
            self.pub_em = self.create_publisher(Bool, "/go2/emergency", 10)
            self.pub_d = self.create_publisher(Float32, "/go2/front_clearance", 10)
            self.create_timer(0.05, self.tick)
            self.get_logger().info(f"stop_distance={self.stop} window={self.window}s corridor={self.geom} ring={self.ring}")

        def on_odom(self, m):
            q = m.pose.pose.orientation
            self.rp = (math.atan2(2 * (q.w * q.x + q.y * q.z), 1 - 2 * (q.x * q.x + q.y * q.y)), math.asin(max(-1.0, min(1.0, 2 * (q.w * q.y - q.z * q.x)))))

        def on_cloud(self, m):
            pts = point_cloud2.read_points_numpy(m, field_names=("x", "y", "z"), skip_nans=True)
            now = time.monotonic(); self.t = now
            self.buf = [(t, p) for t, p in self.buf if now - t <= self.window] + [(now, level(to_base(pts), *self.rp))]

        def tick(self):
            stale = time.monotonic() - self.t > self.stale_s
            pts = np.concatenate([p for _, p in self.buf]) if self.buf else np.zeros((0, 3))
            clear = front_clearance(pts, **self.geom)
            self.pub_flag.publish(Bool(data=obstacle_ahead(clear, self.stop, stale)))
            self.pub_em.publish(Bool(data=bool(stale or ring_intrusion(pts, **self.ring))))
            self.pub_d.publish(Float32(data=float(clear if not stale else 0.0)))

    rclpy.init(); n = Proximity()
    try:
        rclpy.spin(n)
    except KeyboardInterrupt:
        pass
    n.destroy_node(); rclpy.shutdown()


if __name__ == "__main__":
    main()
