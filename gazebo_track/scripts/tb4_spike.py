#!/usr/bin/env python3
"""TurtleBot physics spike (plan step D3): does the wheeled model drive, turn, stop at a wall and climb steps under
bullet-featherstone with gravity? Runs INSIDE the apexnav-jazzy container:
  bash gazebo_track/scripts/tb4_spike.sh            # host wrapper
gz sim server + ros_gz_bridge (cmd_vel, model pose, joint states); an rclpy node publishes cmd_vel at 20 Hz and records the
pose and the wheel joint velocities (the 14 Sep failure mode was both wheels turning the same way on a turn command).
Writes /repo/logs/gz/tb4_spike/result.json and prints one line per test."""
import json, math, os, subprocess, sys, time
import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
from tf2_msgs.msg import TFMessage
from sensor_msgs.msg import JointState
from std_msgs.msg import Float64

WORLD_FILE = sys.argv[1] if len(sys.argv) > 1 else "/repo/gazebo_track/habitatbot_description/test_worlds/tb4_flat.sdf"
WORLD = "tb4_flat"; OUT = "/repo/logs/gz/tb4_spike"; os.makedirs(OUT, exist_ok=True)


def yaw_pitch(q):
    siny = 2 * (q.w * q.z + q.x * q.y); cosy = 1 - 2 * (q.y * q.y + q.z * q.z)
    sinp = max(-1.0, min(1.0, 2 * (q.w * q.y - q.z * q.x)))
    return math.atan2(siny, cosy), math.asin(sinp)


class Spike(Node):
    def __init__(self):
        super().__init__("tb4_spike")
        self.pub = self.create_publisher(Twist, "/habitatbot/cmd_vel", 10)
        self.tilt_pub = self.create_publisher(Float64, "/habitatbot/camera_tilt/cmd_pos", 10); self.tilt = None
        self.p = None; self.wheels = {}
        self.create_subscription(TFMessage, "/model/habitatbot/pose", self.on_pose, 10)
        self.create_subscription(JointState, "/habitatbot/joint_states", self.on_js, 10)

    def on_pose(self, m):
        for t in m.transforms:
            if t.child_frame_id.endswith("habitatbot"):
                tr = t.transform.translation; y, pi = yaw_pitch(t.transform.rotation)
                self.p = dict(x=tr.x, y=tr.y, z=tr.z, yaw=y, pitch=pi)

    def on_js(self, m):
        for n, v in zip(m.name, m.velocity):
            if n.startswith("wheel_"): self.wheels[n] = v
        if "camera_tilt_joint" in m.name: self.tilt = m.position[m.name.index("camera_tilt_joint")]

    def spin_for(self, s):
        end = time.time() + s
        while time.time() < end: rclpy.spin_once(self, timeout_sec=0.01)

    def drive(self, v, w, seconds):
        """publish (v, w) at 20 Hz for `seconds`; returns the mean wheel joint velocities while driving"""
        acc = {}; n = 0; end = time.time() + seconds
        while time.time() < end:
            t = Twist(); t.linear.x = float(v); t.angular.z = float(w); self.pub.publish(t); self.spin_for(0.05)
            for k, x in self.wheels.items(): acc[k] = acc.get(k, 0.0) + x
            n += 1
        for _ in range(10): self.pub.publish(Twist()); self.spin_for(0.05)
        self.spin_for(0.5)
        return {k: round(x / max(n, 1), 3) for k, x in acc.items()}


MODEL_SDF = "/repo/gazebo_track/habitatbot_description/models/turtlebot4_mast/model.sdf"


def respawn(x, y, z, yaw):
    """remove the robot and create it again at the pose: a fresh articulated model (no joint/contact state carried over).
    Teleporting an articulated wheeled model with set_pose after it was pressed against an edge made dartsim diverge."""
    gz = lambda svc, rt, req: subprocess.run(["gz", "service", "-s", f"/world/{WORLD}/{svc}", "--reqtype", rt, "--reptype", "gz.msgs.Boolean",
                                              "--timeout", "5000", "--req", req], capture_output=True, text=True, timeout=30)
    gz("remove", "gz.msgs.Entity", 'name: "habitatbot", type: MODEL'); time.sleep(0.5)
    q = (math.cos(yaw / 2), math.sin(yaw / 2))
    gz("create", "gz.msgs.EntityFactory", f'sdf_filename: "{MODEL_SDF}", name: "habitatbot", pose: {{position: {{x: {x}, y: {y}, z: {z}}}, orientation: {{z: {q[1]}, w: {q[0]}}}}}')
    time.sleep(2.0)


def set_pose(x, y, z, yaw):
    if os.environ.get("RESPAWN", "0") == "1":
        return respawn(x, y, z, yaw)
    if os.environ.get("LIFT", "0") == "1":   # break every contact first: teleport 0.3 m above the target, then down onto it
        _set_pose(x, y, z + 0.3, yaw); time.sleep(0.5)
    _set_pose(x, y, z, yaw)


def _set_pose(x, y, z, yaw):
    q = (math.cos(yaw / 2), math.sin(yaw / 2))
    req = f'name: "habitatbot", position {{x: {x}, y: {y}, z: {z}}}, orientation {{x: 0, y: 0, z: {q[1]}, w: {q[0]}}}'
    subprocess.run(["gz", "service", "-s", f"/world/{WORLD}/set_pose", "--reqtype", "gz.msgs.Pose", "--reptype", "gz.msgs.Boolean",
                    "--timeout", "3000", "--req", req], capture_output=True, text=True, timeout=20)


def main():
    sim = subprocess.Popen(["gz", "sim", "-s", "-r", "--headless-rendering", WORLD_FILE], stdout=subprocess.DEVNULL, stderr=open(f"{OUT}/gz_server.log", "w"))
    bridge = subprocess.Popen(["ros2", "run", "ros_gz_bridge", "parameter_bridge",
                               "/habitatbot/cmd_vel@geometry_msgs/msg/Twist]gz.msgs.Twist",
                               "/model/habitatbot/pose@tf2_msgs/msg/TFMessage[gz.msgs.Pose_V",
                               "/habitatbot/joint_states@sensor_msgs/msg/JointState[gz.msgs.Model",
                               "/habitatbot/camera_tilt/cmd_pos@std_msgs/msg/Float64]gz.msgs.Double"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    rclpy.init(); n = Spike(); res = {"world": WORLD_FILE, "tests": {}}
    try:
        t0 = time.time()
        while n.p is None and time.time() - t0 < 90: n.spin_for(0.5)
        n.spin_for(3.0); res["settled"] = dict(n.p) if n.p else None; print("settled", res["settled"], flush=True)
        if n.p is None: res["error"] = "no pose"; return
        t0 = time.time(); trace = []   # camera tilt: command +0.524 rad (look down 30 deg) and time the settling within 1.5 deg
        while time.time() - t0 < 3.0:
            n.tilt_pub.publish(Float64(data=0.524)); n.spin_for(0.05); trace.append((round(time.time() - t0, 2), n.tilt))
        settled = next((tt for tt, v in trace if v is not None and abs(v - 0.524) < math.radians(1.5)), None)
        res["tests"]["tilt_look_down"] = dict(settle_s=settled, final=trace[-1][1])
        for _ in range(20): n.tilt_pub.publish(Float64(data=0.0)); n.spin_for(0.05)
        p0 = dict(n.p); wv = n.drive(0.2, 0.0, 2.0); p1 = dict(n.p)
        res["tests"]["forward_0.2mps_2s"] = dict(dx=p1["x"] - p0["x"], dy=p1["y"] - p0["y"], dyaw=p1["yaw"] - p0["yaw"], pitch=p1["pitch"], wheel_vel=wv)
        wv = n.drive(0.0, 0.8, 2.0); p2 = dict(n.p)
        res["tests"]["turn_0.8radps_2s"] = dict(dyaw=math.atan2(math.sin(p2["yaw"] - p1["yaw"]), math.cos(p2["yaw"] - p1["yaw"])),
                                                dxy=math.hypot(p2["x"] - p1["x"], p2["y"] - p1["y"]), wheel_vel=wv)
        set_pose(1.0, 0.0, 0.005, 0.0); n.spin_for(1.5); wv = n.drive(0.25, 0.0, 6.0); p3 = dict(n.p)
        res["tests"]["wall_at_x2"] = dict(x_final=p3["x"], tunnelled=p3["x"] > 2.0, pitch=p3["pitch"], z=p3["z"], wheel_vel=wv)
        for h, y in ((0.01, 8.0), (0.015, 10.0), (0.02, 2.0), (0.05, 4.0), (0.10, 6.0)):
            set_pose(0.6, y, 0.005, 0.0); n.spin_for(1.5); n.drive(0.25, 0.0, 5.0); p = dict(n.p)
            res["tests"][f"step_{h * 100:g}cm"] = dict(x_final=p["x"], z_final=p["z"], climbed=p["x"] > 1.2 and p["z"] > h * 0.6, pitch=p["pitch"])
        for k, v in res["tests"].items():
            print(k, {a: (round(b, 3) if isinstance(b, float) else b) for a, b in v.items()}, flush=True)
    finally:
        json.dump(res, open(f"{OUT}/result.json", "w"), indent=1)
        for proc in (bridge, sim):
            proc.terminate()
            try: proc.wait(10)
            except Exception: proc.kill()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
