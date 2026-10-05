#!/usr/bin/env python3
"""Log the robot's world pose (bridged /model/habitatbot/pose, tf2_msgs/TFMessage) to CSV: host_time, x, y, z, roll, pitch, yaw (deg).
Usage inside the sim container: python3 log_pose_topic.py <out.csv> [model_name] [max_hz]"""
import sys, math, time, rclpy
from rclpy.node import Node
from tf2_msgs.msg import TFMessage
def rpy(q):
    x, y, z, w = q.x, q.y, q.z, q.w
    r = math.atan2(2 * (w * x + y * z), 1 - 2 * (x * x + y * y)); p = math.asin(max(-1.0, min(1.0, 2 * (w * y - z * x)))); yw = math.atan2(2 * (w * z + x * y), 1 - 2 * (y * y + z * z))
    return math.degrees(r), math.degrees(p), math.degrees(yw)
class L(Node):
    def __init__(self, out, model, hz):
        super().__init__("pose_logger"); self.f = open(out, "a"); self.model = model; self.dt = 1.0 / hz; self.last = 0.0
        self.create_subscription(TFMessage, f"/model/{model}/pose", self.cb, 10); self.get_logger().info(f"logging /model/{model}/pose -> {out}")
    def cb(self, m):
        now = time.time()
        if now - self.last < self.dt: return
        for t in m.transforms:
            if t.child_frame_id == self.model:
                r, p, y = rpy(t.transform.rotation); tr = t.transform.translation
                self.f.write(f"{now:.3f},{tr.x:.4f},{tr.y:.4f},{tr.z:.4f},{r:.2f},{p:.2f},{y:.2f}\n"); self.f.flush(); self.last = now
if __name__ == "__main__":
    rclpy.init(); n = L(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "habitatbot", float(sys.argv[3]) if len(sys.argv) > 3 else 10.0)
    try: rclpy.spin(n)
    except KeyboardInterrupt: pass
