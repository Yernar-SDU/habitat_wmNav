"""Loopback test through rosbridge: publish Int32 + Image + custom msg, subscribe to them, check round trip.
Run in the container: ros2 launch rosbridge_server rosbridge_websocket_launch.xml
Then on the host:     PYTHONPATH=gazebo_track/ros2shim/shadow:gazebo_track python gazebo_track/ros2shim/selftest.py"""
import time, numpy as np
import rclpy
from rclpy.node import Node
from std_msgs.msg import Int32, String
from sensor_msgs.msg import Image
from nav_msgs.msg import Odometry
from plan_env.msg import MultipleMasksWithConfidence
from cv_bridge import CvBridge

class T(Node):
    def __init__(self):
        super().__init__("ros2shim_selftest")
        self.got = {}
        self.p_int = self.create_publisher(Int32, "/shim_test/int", 10)
        self.p_img = self.create_publisher(Image, "/shim_test/img", 10)
        self.p_odom = self.create_publisher(Odometry, "/shim_test/odom", 10)
        self.p_mm = self.create_publisher(MultipleMasksWithConfidence, "/shim_test/mm", 10)
        self.create_subscription(Int32, "/shim_test/int", lambda m: self.got.__setitem__("int", m.data), 10)
        self.create_subscription(Image, "/shim_test/img", lambda m: self.got.__setitem__("img", m), 10)
        self.create_subscription(Odometry, "/shim_test/odom", lambda m: self.got.__setitem__("odom", m.pose.pose.position.x), 10)
        self.create_subscription(MultipleMasksWithConfidence, "/shim_test/mm", lambda m: self.got.__setitem__("mm", (len(m.point_clouds), m.confidence_scores)), 10)

def main():
    rclpy.init(); n = T(); b = CvBridge()
    time.sleep(1.0)  # let advertise/subscribe settle
    depth = (np.random.rand(480, 640).astype(np.float32))
    for _ in range(3):
        n.p_int.publish(Int32(data=42))
        n.p_img.publish(b.cv2_to_imgmsg(depth, encoding="passthrough"))
        o = Odometry(); o.pose.pose.position.x = 1.5; o.header.frame_id = "world"; n.p_odom.publish(o)
        n.p_mm.publish(MultipleMasksWithConfidence(confidence_scores=[0.5, 0.9], label_indices=[1, 2]))
        rclpy.spin_once(n, timeout_sec=0.5)
    t0 = time.time()
    while time.time() - t0 < 5 and len(n.got) < 4: rclpy.spin_once(n, timeout_sec=0.2)
    img = n.got.get("img")
    back = b.imgmsg_to_cv2(img) if img else None
    ok_img = back is not None and back.shape == (480, 640) and np.allclose(back, depth)
    print("int:", n.got.get("int"), "| img roundtrip:", ok_img, "| odom x:", n.got.get("odom"), "| mm:", n.got.get("mm"))
    print("PASS" if (n.got.get("int") == 42 and ok_img and n.got.get("odom") == 1.5 and n.got.get("mm")[0] == 0 and all(abs(a-b) < 1e-6 for a, b in zip(n.got.get("mm")[1], [0.5, 0.9]))) else "FAIL")
    rclpy.shutdown()

if __name__ == "__main__":
    main()
