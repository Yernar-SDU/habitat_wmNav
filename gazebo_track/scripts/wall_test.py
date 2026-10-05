"""Drive forward until the wall stops the robot; report per-step displacement, contacts and final pose (tunnelling check).
   docker exec gzsim0 /entrypoint.sh bash -c 'cd /ws/src/gazebo_track/objectnav_evaluator && PYTHONPATH=.:/repo/gazebo_track/scripts:$PYTHONPATH python3 /repo/gazebo_track/scripts/wall_test.py'"""
import math, time, rclpy
from exec_test import T
from objectnav_evaluator.executor import Executor, MOVE_FORWARD
rclpy.init(); n = T(); t0 = time.time()
while n.gt is None and time.time() - t0 < 10: rclpy.spin_once(n, timeout_sec=0.1)
ex = Executor(n, lambda: n.gt, n.contact, lambda: n.tilt)
p0 = n.gt; print("start", [round(v, 3) for v in p0])
for i in range(14):
    r = ex.execute(MOVE_FORWARD)
    p = n.gt; print(f"step {i:2d} achieved {r['achieved']:.3f} collided {r['collided']} pos ({p[0]:.3f}, {p[1]:.3f})")
    if r["collided"] or r["achieved"] < 0.02:
        # try twice more to see whether repeated pushes tunnel through
        for j in range(2):
            r2 = ex.execute(MOVE_FORWARD); p = n.gt; print(f"   push {j} achieved {r2['achieved']:.3f} collided {r2['collided']} pos ({p[0]:.3f}, {p[1]:.3f})")
        break
print("stats", ex.stats)
