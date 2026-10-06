#!/usr/bin/env python3
"""Save every frame of a ROS 2 image topic as PNG (runs inside the sim container: python3 + rclpy; PNG via cv2, PIL or zlib).
Usage: python3 save_image_topic.py <topic> <out_dir> [max_hz] [png|jpg]   files: <out_dir>/frame_00000.<ext> + times.csv (index, ros time, wall time)
JPEG (quality 92) is ~5x faster to write than PNG: needed for 30 Hz video capture (PNG topped out at 15 Hz)."""
import os, sys, struct, zlib, time
import numpy as np, rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy, HistoryPolicy
from sensor_msgs.msg import Image

def write_png(path, rgb):
    try:
        import cv2; cv2.imwrite(path, rgb[:, :, ::-1]); return
    except Exception: pass
    try:
        from PIL import Image as PImage; PImage.fromarray(rgb).save(path); return
    except Exception: pass
    h, w = rgb.shape[:2]; raw = b"".join(b"\x00" + rgb[y].tobytes() for y in range(h))
    def chunk(t, d): return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    open(path, "wb").write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))

class Saver(Node):
    def __init__(self, topic, out, max_hz):
        super().__init__("image_saver"); os.makedirs(out, exist_ok=True); self.out = out; self.i = 0; self.last = 0.0; self.min_dt = 1.0 / max_hz if max_hz > 0 else 0.0
        self.csv = open(os.path.join(out, "times.csv"), "a")
        qos = QoSProfile(reliability=ReliabilityPolicy.BEST_EFFORT, history=HistoryPolicy.KEEP_LAST, depth=5)
        self.create_subscription(Image, topic, self.cb, qos); self.get_logger().info(f"saving {topic} -> {out}")
    def cb(self, m):
        t = m.header.stamp.sec + m.header.stamp.nanosec * 1e-9; now = time.time()
        if now - self.last < self.min_dt: return
        self.last = now
        arr = np.frombuffer(m.data, np.uint8).reshape(m.height, m.width, -1)[:, :, :3]
        if m.encoding.startswith("bgr"): arr = arr[:, :, ::-1]
        if self.fmt == "jpg":
            import cv2; cv2.imwrite(os.path.join(self.out, f"frame_{self.i:05d}.jpg"), np.ascontiguousarray(arr[:, :, ::-1]), [cv2.IMWRITE_JPEG_QUALITY, 92])
        else:
            write_png(os.path.join(self.out, f"frame_{self.i:05d}.png"), np.ascontiguousarray(arr))
        self.csv.write(f"{self.i},{t:.3f},{now:.3f}\n"); self.csv.flush(); self.i += 1

if __name__ == "__main__":
    rclpy.init(); n = Saver(sys.argv[1], sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else 0.0)
    n.fmt = sys.argv[4] if len(sys.argv) > 4 else "png"
    try: rclpy.spin(n)
    except KeyboardInterrupt: pass
