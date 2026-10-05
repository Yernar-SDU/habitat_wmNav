#!/usr/bin/env python3
"""Head-on wall test for the video clips (inside the sim container, robot spawned ~0.9 m in front of a wall, facing it):
N MOVE_FORWARD pushes with the progress executor in one of two variants.
  nohold : no attitude/height hold and no return-to-pre-action-pose (the 15 Sep 2026 intermediate executor: the body rides up)
  hold   : the final contract (attitude/height hold + return to the pre-action pose)
Logs pushes to <out>/pushes.csv: host_time_start, host_time_end, push, achieved, collided, pitch_deg, z.
Usage: docker exec gzsim0 /entrypoint.sh bash -c 'cd /ws/src/gazebo_track/objectnav_evaluator && PYTHONPATH=.:/repo/gazebo_track/scripts:$PYTHONPATH python3 /repo/gazebo_track/scripts/rideup_test.py <nohold|hold> <out_dir> [n_pushes]'"""
import sys, os, math, time, rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from tf2_msgs.msg import TFMessage
from sensor_msgs.msg import JointState
from ros_gz_interfaces.msg import Contacts
from tf_transformations import euler_from_quaternion
from objectnav_evaluator.executor import Executor, MOVE_FORWARD

class T(Node):
    def __init__(s):
        super().__init__("rideup_test"); s.gt = None; s.rpz = (0.0, 0.0, 0.0); s.tilt = 0.0; s.c = False; s.ct = 0.0
        s.create_subscription(TFMessage, "/model/habitatbot/pose", s.on_gt, qos_profile_sensor_data)
        s.create_subscription(JointState, "/habitatbot/joint_states", s.on_j, qos_profile_sensor_data)
        s.create_subscription(Contacts, "/habitatbot/contacts", s.on_c, qos_profile_sensor_data)
    def on_gt(s, m):
        for t in m.transforms:
            if t.child_frame_id.endswith("habitatbot"):
                tr, q = t.transform.translation, t.transform.rotation; r, p, y = euler_from_quaternion([q.x, q.y, q.z, q.w])
                s.gt = (tr.x, tr.y, y); s.rpz = (r, p, tr.z)
    def on_j(s, m):
        if "camera_tilt_joint" in m.name: s.tilt = m.position[m.name.index("camera_tilt_joint")]
    def on_c(s, m):
        if len(m.contacts) > 0: s.c = True; s.ct = time.time()
    def contact(s):
        r = s.c and time.time() - s.ct < 0.2; s.c = False; return r

class NoRelease(Executor):
    def _release(self, start, **kw): pass   # the intermediate executor: a blocked push leaves the body where it stopped

if __name__ == "__main__":
    mode, out = sys.argv[1], sys.argv[2]; n_push = int(sys.argv[3]) if len(sys.argv) > 3 else 20; os.makedirs(out, exist_ok=True)
    rclpy.init(); n = T(); t0 = time.time()
    while n.gt is None and time.time() - t0 < 15: rclpy.spin_once(n, timeout_sec=0.1)
    if n.gt is None: print("no GT pose"); raise SystemExit(1)
    if mode == "nohold": ex = NoRelease(n, lambda: n.gt, n.contact, lambda: n.tilt, block_mode="progress", attitude_fn=None)
    else: ex = Executor(n, lambda: n.gt, n.contact, lambda: n.tilt, block_mode="progress", attitude_fn=lambda: n.rpz)
    z0 = n.rpz[2]; ex.set_z_ref(z0) if hasattr(ex, "set_z_ref") else None
    f = open(os.path.join(out, "pushes.csv"), "w"); print(f"{mode}: start", [round(v, 3) for v in n.gt], "z", round(z0, 3))
    for i in range(n_push):
        ta = time.time(); r = ex.execute(MOVE_FORWARD); tb = time.time(); rp = n.rpz
        line = f"{ta:.3f},{tb:.3f},{i+1},{r['achieved']:.4f},{int(r['collided'])},{math.degrees(rp[1]):.2f},{rp[2]-z0:.3f}"
        f.write(line + "\n"); f.flush(); print("push", line)
    print("done", ex.stats)
