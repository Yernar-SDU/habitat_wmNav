"""Compare the bridge's published pose (/habitat/odom, from the selected pose_source) against ground truth while driving a
short pattern. Run inside a sim container launched with pose_source:=slam (or gt_drift):
   docker exec gzsim2 /entrypoint.sh bash -c 'cd /ws/src/gazebo_track/objectnav_evaluator && PYTHONPATH=.:/repo/gazebo_track/scripts:$PYTHONPATH python3 /repo/gazebo_track/scripts/pose_source_test.py'"""
import math, time, rclpy
from rclpy.qos import qos_profile_sensor_data, QoSProfile, ReliabilityPolicy, DurabilityPolicy
from nav_msgs.msg import Odometry
from geometry_msgs.msg import PoseStamped
from tf_transformations import euler_from_quaternion
from exec_test import T
from objectnav_evaluator.executor import Executor, MOVE_FORWARD, TURN_LEFT, TURN_RIGHT

class P(T):
    def __init__(s):
        super().__init__(); s.est = None
        s.create_subscription(Odometry, "/habitat/odom", s.on_est, QoSProfile(depth=10, reliability=ReliabilityPolicy.RELIABLE))
        s.pub_origin = s.create_publisher(PoseStamped, "/evaluator/episode_origin", QoSProfile(depth=1, reliability=ReliabilityPolicy.RELIABLE, durability=DurabilityPolicy.TRANSIENT_LOCAL))
    def on_est(s, m):
        p, q = m.pose.pose.position, m.pose.pose.orientation; s.est = (p.x, p.y, euler_from_quaternion([q.x, q.y, q.z, q.w])[2])

rclpy.init(); n = P(); t0 = time.time()
while (n.gt is None or n.est is None) and time.time() - t0 < 20: rclpy.spin_once(n, timeout_sec=0.1)
if n.gt is None or n.est is None: print("no gt/est pose", n.gt, n.est); raise SystemExit(1)
# set the episode origin at the current GT pose so gt-based sources become relative like slam's map frame
from geometry_msgs.msg import Pose, Point, Quaternion
from tf_transformations import quaternion_from_euler
o = PoseStamped(); o.header.frame_id = "world"; q = quaternion_from_euler(0, 0, n.gt[2])
o.pose = Pose(position=Point(x=n.gt[0], y=n.gt[1], z=0.0), orientation=Quaternion(x=q[0], y=q[1], z=q[2], w=q[3])); n.pub_origin.publish(o)
g0 = n.gt; time.sleep(1.0); rclpy.spin_once(n, timeout_sec=0.2)
def rel(g):  # GT relative to the origin (x, y, yaw)
    dx, dy = g[0] - g0[0], g[1] - g0[1]; c, s_ = math.cos(-g0[2]), math.sin(-g0[2])
    return (c * dx - s_ * dy, s_ * dx + c * dy, (g[2] - g0[2] + math.pi) % (2 * math.pi) - math.pi)
ex = Executor(n, lambda: n.gt, n.contact, lambda: n.tilt)
seq = [MOVE_FORWARD] * 4 + [TURN_LEFT] * 3 + [MOVE_FORWARD] * 4 + [TURN_RIGHT] * 6 + [MOVE_FORWARD] * 4
errs = []
for i, a in enumerate(seq):
    r = ex.execute(a); rclpy.spin_once(n, timeout_sec=0.3)
    gr = rel(n.gt); e = n.est
    ep = math.hypot(gr[0] - e[0], gr[1] - e[1]); ey = math.degrees((gr[2] - e[2] + math.pi) % (2 * math.pi) - math.pi)
    errs.append((ep, abs(ey)))
    if i % 3 == 0 or r["collided"]: print(f"{i:2d} {r['action']:12s} gt_rel=({gr[0]:.2f},{gr[1]:.2f},{math.degrees(gr[2]):.0f}) est=({e[0]:.2f},{e[1]:.2f},{math.degrees(e[2]):.0f}) err_pos={ep:.3f} m err_yaw={ey:.1f} deg coll={r['collided']}")
print(f"pose error over {len(seq)} actions: mean {sum(e[0] for e in errs)/len(errs):.3f} m, max {max(e[0] for e in errs):.3f} m; yaw mean {sum(e[1] for e in errs)/len(errs):.1f} deg, max {max(e[1] for e in errs):.1f} deg; path {ex.stats['path_length']:.2f} m")
