"""Exercise the discrete executor on the live HabitatBot (inside the sim container):
   docker exec gzsim0 /entrypoint.sh bash -c 'cd /ws/src/gazebo_track/objectnav_evaluator && PYTHONPATH=.:$PYTHONPATH python3 /repo/gazebo_track/scripts/exec_test.py'"""
import math, time, rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from tf2_msgs.msg import TFMessage
from sensor_msgs.msg import JointState
from ros_gz_interfaces.msg import Contacts
from tf_transformations import euler_from_quaternion
from objectnav_evaluator.executor import Executor, MOVE_FORWARD, TURN_LEFT, TURN_DOWN, TURN_UP

class T(Node):
    def __init__(s):
        super().__init__("exec_test"); s.gt = None; s.tilt = 0.0; s.c = False; s.ct = 0.0
        s.create_subscription(TFMessage, "/model/habitatbot/pose", s.on_gt, qos_profile_sensor_data)
        s.create_subscription(JointState, "/habitatbot/joint_states", s.on_j, qos_profile_sensor_data)
        s.create_subscription(Contacts, "/habitatbot/contacts", s.on_c, qos_profile_sensor_data)
    def on_gt(s, m):
        for t in m.transforms:
            if t.child_frame_id.endswith("habitatbot"):
                tr, q = t.transform.translation, t.transform.rotation; s.gt = (tr.x, tr.y, euler_from_quaternion([q.x, q.y, q.z, q.w])[2])
    def on_j(s, m):
        if "camera_tilt_joint" in m.name: s.tilt = m.position[m.name.index("camera_tilt_joint")]
    def on_c(s, m):
        if len(m.contacts) > 0: s.c = True; s.ct = time.time()
    def contact(s):
        r = s.c and time.time() - s.ct < 0.2; s.c = False; return r

if __name__ == "__main__":
    rclpy.init(); n = T(); t0 = time.time()
    while n.gt is None and time.time() - t0 < 10: rclpy.spin_once(n, timeout_sec=0.1)
    ex = Executor(n, lambda: n.gt, n.contact, lambda: n.tilt)
    if n.gt is None: print("no GT pose received"); raise SystemExit(1)
    p0 = n.gt; print("start", [round(v, 3) for v in p0])
    for a in [MOVE_FORWARD, MOVE_FORWARD, TURN_LEFT, TURN_LEFT, TURN_LEFT, MOVE_FORWARD, TURN_DOWN, TURN_UP]:
        r = ex.execute(a); print(f"{r['action']:13s} achieved {r['achieved']:.3f} collided {r['collided']} dur {r['duration']:.2f}s")
    p1 = n.gt
    print("end", [round(v, 3) for v in p1], "| displacement", round(math.hypot(p1[0] - p0[0], p1[1] - p0[1]), 3), "m | yaw change",
          round(math.degrees((p1[2] - p0[2] + math.pi) % (2 * math.pi) - math.pi), 1), "deg | tilt now", round(n.tilt, 3))
    print("stats", ex.stats)
