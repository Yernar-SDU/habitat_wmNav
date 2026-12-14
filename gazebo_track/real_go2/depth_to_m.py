#!/usr/bin/env python3
"""RealSense aligned depth (16UC1, millimetres) -> 32FC1 metres for habitat_iface_bridge (which expects Gazebo's metric depth).

  python3 depth_to_m.py --ros-args -p in_topic:=/go2/camera/aligned_depth_to_color/image_raw -p out_topic:=/go2/camera/depth_image
A RealSense reports 0 where it has no depth. Those pixels become NaN; the bridge maps non-finite depth to depth_max (5 m),
which ApexNav's planner ignores (depth_filter_maxdist 4.99 m), so a missing return is never read as free space nearby.
"""
import numpy as np


def depth_mm_to_m(arr):
    a = np.asarray(arr)
    d = a.astype(np.float32) / 1000.0
    d[a == 0] = np.nan
    return d


def main():
    import rclpy
    from rclpy.node import Node
    from rclpy.qos import qos_profile_sensor_data
    from sensor_msgs.msg import Image

    class DepthToM(Node):
        def __init__(self):
            super().__init__("go2_depth_to_m")
            self.declare_parameter("in_topic", "/go2/camera/aligned_depth_to_color/image_raw")
            self.declare_parameter("out_topic", "/go2/camera/depth_image")
            self.pub = self.create_publisher(Image, self.get_parameter("out_topic").value, qos_profile_sensor_data)
            self.create_subscription(Image, self.get_parameter("in_topic").value, self.on_depth, qos_profile_sensor_data)

        def on_depth(self, m):
            if m.encoding not in ("16UC1", "mono16"):
                self.get_logger().error(f"unexpected depth encoding {m.encoding}", throttle_duration_sec=5.0); return
            dt = np.dtype(np.uint16).newbyteorder(">" if m.is_bigendian else "<")
            a = np.frombuffer(m.data, dtype=dt).reshape(m.height, m.step // 2)[:, :m.width]
            d = depth_mm_to_m(a)
            self.pub.publish(Image(header=m.header, height=m.height, width=m.width, encoding="32FC1", is_bigendian=0,
                                   step=m.width * 4, data=d.astype("<f4").tobytes()))

    rclpy.init(); n = DepthToM()
    try:
        rclpy.spin(n)
    except KeyboardInterrupt:
        pass
    n.destroy_node(); rclpy.shutdown()


if __name__ == "__main__":
    main()
