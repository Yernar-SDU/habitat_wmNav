#!/usr/bin/env python3
"""Replay camera for dry runs without a RealSense: publishes saved 640x480 frames (PNG) and a constant depth at 10 Hz, with
equal stamps, on the topics the real launch uses (/go2/camera/color/image_raw rgb8, /go2/camera/depth_image 32FC1 metres).

  python3 fake_camera.py --ros-args -p frames:=/repo/logs/gz/c2s_subset200_r1/00861-GLAQ4DNUx5U/frames_003_id19_bed -p depth_m:=2.5
"""
import glob
import os

import numpy as np


def main():
    import cv2
    import rclpy
    from rclpy.node import Node
    from rclpy.qos import qos_profile_sensor_data
    from sensor_msgs.msg import Image

    class FakeCamera(Node):
        def __init__(self):
            super().__init__("go2_fake_camera")
            self.declare_parameter("frames", ""); self.declare_parameter("depth_m", 2.5); self.declare_parameter("rate_hz", 10.0)
            files = sorted(glob.glob(os.path.join(self.get_parameter("frames").value, "*.png")))
            if not files:
                raise SystemExit("no PNG frames found (parameter frames)")
            self.imgs = [cv2.cvtColor(cv2.imread(f), cv2.COLOR_BGR2RGB) for f in files]
            h, w = self.imgs[0].shape[:2]
            self.depth = np.full((h, w), float(self.get_parameter("depth_m").value), np.float32)
            self.pub_rgb = self.create_publisher(Image, "/go2/camera/color/image_raw", qos_profile_sensor_data)
            self.pub_d = self.create_publisher(Image, "/go2/camera/depth_image", qos_profile_sensor_data)
            self.k = 0; self.create_timer(1.0 / float(self.get_parameter("rate_hz").value), self.tick)
            self.get_logger().info(f"replaying {len(files)} frames ({w}x{h}), depth {self.depth[0, 0]} m")

        def tick(self):
            img = self.imgs[(self.k // 10) % len(self.imgs)]; self.k += 1     # a new frame every second
            stamp = self.get_clock().now().to_msg(); h, w = img.shape[:2]
            rgb = Image(height=h, width=w, encoding="rgb8", is_bigendian=0, step=w * 3, data=img.tobytes()); rgb.header.stamp = stamp
            rgb.header.frame_id = "go2_camera"
            d = Image(height=h, width=w, encoding="32FC1", is_bigendian=0, step=w * 4, data=self.depth.tobytes()); d.header = rgb.header
            self.pub_rgb.publish(rgb); self.pub_d.publish(d)

    rclpy.init(); n = FakeCamera()
    try:
        rclpy.spin(n)
    except KeyboardInterrupt:
        pass
    n.destroy_node(); rclpy.shutdown()


if __name__ == "__main__":
    main()
