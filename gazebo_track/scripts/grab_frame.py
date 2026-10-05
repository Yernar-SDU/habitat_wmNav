"""Grab one RGB + depth frame from the Habitat contract topics and sample the GT pose. Run inside the sim container:
   docker exec -i gzsim0 /entrypoint.sh python3 /repo/gazebo_track/scripts/grab_frame.py /repo/gazebo_track/logs/frame"""
import sys, time, struct, zlib
import numpy as np, rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Image
from tf2_msgs.msg import TFMessage

def png(path, arr):
    h, w = arr.shape[:2]; c = 1 if arr.ndim == 2 else arr.shape[2]
    raw = b"".join(b"\x00" + arr[i].tobytes() for i in range(h))
    def chunk(t, d): return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2 if c == 3 else 0, 0, 0, 0)
    open(path, "wb").write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))

class G(Node):
    def __init__(s):
        super().__init__("grab"); s.rgb = None; s.depth = None; s.poses = []
        s.create_subscription(Image, "/habitat/camera_rgb", lambda m: setattr(s, "rgb", m), qos_profile_sensor_data)
        s.create_subscription(Image, "/habitat/camera_depth", lambda m: setattr(s, "depth", m), qos_profile_sensor_data)
        s.create_subscription(TFMessage, "/model/habitatbot/pose", s.on_tf, qos_profile_sensor_data)
    def on_tf(s, m):
        for t in m.transforms:
            if t.child_frame_id.endswith("habitatbot"):
                tr = t.transform.translation; s.poses.append((time.time(), tr.x, tr.y, tr.z))

out = sys.argv[1] if len(sys.argv) > 1 else "/tmp/frame"
rclpy.init(); g = G(); t0 = time.time()
while time.time() - t0 < 6: rclpy.spin_once(g, timeout_sec=0.1)
if g.rgb is None or g.depth is None:
    print("no frames received"); sys.exit(1)
rgb = np.frombuffer(g.rgb.data, np.uint8).reshape(g.rgb.height, g.rgb.width, -1)[:, :, :3]
d = np.frombuffer(g.depth.data, np.float32).reshape(g.depth.height, g.depth.width)
print("rgb", g.rgb.encoding, rgb.shape, "mean", rgb.mean().round(1), "std", rgb.std().round(1),
      "| depth norm min/mean/max", d.min().round(3), d.mean().round(3), d.max().round(3), "frac>=1:", (d >= 0.999).mean().round(3))
png(out + "_rgb.png", np.ascontiguousarray(rgb)); png(out + "_depth.png", (np.clip(d, 0, 1) * 255).astype(np.uint8))
p = g.poses
if p:
    print("pose first", [round(v, 3) for v in p[0][1:]], "last", [round(v, 3) for v in p[-1][1:]],
          "moved(m)", round(float(np.hypot(p[-1][1] - p[0][1], p[-1][2] - p[0][2])), 4), "over", round(p[-1][0] - p[0][0], 1), "s")
