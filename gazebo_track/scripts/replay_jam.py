"""Replay an action sequence on the live HabitatBot from a given start pose and probe the 'jam' (blocked in every heading) state.
   docker exec <sim> /entrypoint.sh bash -c 'cd /ws/src/gazebo_track/objectnav_evaluator && PYTHONPATH=.:$PYTHONPATH python3 /repo/gazebo_track/scripts/replay_jam.py <world> x y z yaw_deg "FFRFRRFF"'
After the sequence: if the last move was blocked, try (a) forward again, (b) back off 5 cm then forward, (c) turn 90 deg then forward."""
import math, sys, time, subprocess, rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from tf2_msgs.msg import TFMessage
from sensor_msgs.msg import JointState
from ros_gz_interfaces.msg import Contacts
from tf_transformations import euler_from_quaternion
from objectnav_evaluator.executor import Executor, MOVE_FORWARD, TURN_LEFT, TURN_RIGHT, TURN_DOWN, TURN_UP
A = {"F": MOVE_FORWARD, "L": TURN_LEFT, "R": TURN_RIGHT, "D": TURN_DOWN, "U": TURN_UP}

class T(Node):
    def __init__(s):
        super().__init__("replay_jam"); s.gt = None; s.tilt = 0.0; s.c = False; s.ct = 0.0; s.ncontacts = 0; s.last_names = set()
        s.create_subscription(TFMessage, "/model/habitatbot/pose", s.on_gt, qos_profile_sensor_data)
        s.create_subscription(JointState, "/habitatbot/joint_states", s.on_j, qos_profile_sensor_data)
        s.create_subscription(Contacts, "/habitatbot/contacts", s.on_c, qos_profile_sensor_data)
    def on_gt(s, m):
        for t in m.transforms:
            if t.child_frame_id.endswith("habitatbot"):
                tr, q = t.transform.translation, t.transform.rotation
                s.gt = (tr.x, tr.y, euler_from_quaternion([q.x, q.y, q.z, q.w])[2]); s.gtz = tr.z; s.rp = euler_from_quaternion([q.x, q.y, q.z, q.w])[:2]
    def on_j(s, m):
        if "camera_tilt_joint" in m.name: s.tilt = m.position[m.name.index("camera_tilt_joint")]
    def on_c(s, m):
        if len(m.contacts) > 0:
            s.c = True; s.ct = time.time(); s.ncontacts += 1
            for c in m.contacts:
                s.last_names.add(c.collision2.name if "habitatbot" in c.collision1.name else c.collision1.name)
                if c.positions: s.last_pos = (c.positions[0].x, c.positions[0].y, c.positions[0].z)
    def contact(s):
        r = s.c and time.time() - s.ct < 0.2; s.c = False; return r

def set_pose(world, x, y, z, yaw):
    req = f'name: "habitatbot", position {{x: {x}, y: {y}, z: {z}}}, orientation {{x: 0, y: 0, z: {math.sin(yaw/2)}, w: {math.cos(yaw/2)}}}'
    subprocess.run(["gz", "service", "-s", f"/world/{world}/set_pose", "--reqtype", "gz.msgs.Pose", "--reptype", "gz.msgs.Boolean", "--timeout", "3000", "--req", req], capture_output=True)

if __name__ == "__main__":
    world, x, y, z, yawd, seq = sys.argv[1], *map(float, sys.argv[2:6]), sys.argv[6]
    rclpy.init(); n = T(); t0 = time.time()
    while n.gt is None and time.time() - t0 < 10: rclpy.spin_once(n, timeout_sec=0.1)
    mode = sys.argv[7] if len(sys.argv) > 7 else "contact"; print("block_mode", mode)
    hold = (len(sys.argv) > 8 and sys.argv[8] == "hold"); print("attitude hold", hold)
    ex = Executor(n, lambda: n.gt, n.contact, lambda: n.tilt, block_mode=mode, attitude_fn=(lambda: (n.rp[0], n.rp[1], n.gtz)) if hold else None)
    if hold: ex.set_z_ref(z)
    ex._settle(0.4)            # make sure no stale velocity command is active before teleporting
    for attempt in range(5):   # gz set_pose can time out while the sim is still loading -> verify and retry
        set_pose(world, x, y, z, math.radians(yawd)); time.sleep(1.5); ex._settle(0.5)
        if n.gt and math.hypot(n.gt[0] - x, n.gt[1] - y) < 0.02: break
        print(f"set_pose not applied (robot at {n.gt[:2] if n.gt else None}), retrying", flush=True); time.sleep(3)
    def show(tag, r=None):
        p = n.gt; print(f"{tag:28s} pos=({p[0]:.3f},{p[1]:.3f}) z={n.gtz:.3f} yaw={math.degrees(p[2]):.0f} roll/pitch={math.degrees(n.rp[0]):.1f}/{math.degrees(n.rp[1]):.1f}"
              + (f" | achieved {r['achieved']:.3f} coll {r['collided']}" if r else "") + f" | contacts so far {n.ncontacts} with {sorted(n.last_names)}" + (f" at {tuple(round(v,3) for v in n.last_pos)}" if hasattr(n,'last_pos') else ""), flush=True)
    show("start")
    for i, ch in enumerate(seq):
        r = ex.execute(A[ch]); show(f"step {i} {r['action']}", r)
    # probes
    r = ex.execute(MOVE_FORWARD); show("probe: forward again", r)
    ex._cmd(-0.2, 0.0); t = time.time()
    while time.time() - t < 0.25: ex._spin(ex.dt)
    ex._cmd(0, 0); ex._settle(0.2); show("probe: after 5 cm back-off")
    r = ex.execute(MOVE_FORWARD); show("probe: forward after back-off", r)
    for k in range(3): ex.execute(TURN_LEFT)
    r = ex.execute(MOVE_FORWARD); show("probe: forward after +90 deg", r)
    print("stats", ex.stats)
