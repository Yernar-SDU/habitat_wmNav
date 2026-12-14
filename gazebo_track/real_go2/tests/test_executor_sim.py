"""Regression test of objectnav_evaluator/executor.py with a simulated holonomic body and a fake clock (no ROS, no robot).
Checks (1) that the simulator defaults behave as before, (2) why a legged robot needs the Go2 settings: a velocity dead band
leaves the default forward stuck short of its target until the 8 s timeout, and (3) the Go2 settings: forwards and turns
complete, and a forward blocked by an obstacle ahead (the driver refuses forward motion) steps back to the start."""
import math
import os
import sys
import types

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "objectnav_evaluator"))


class _V:
    def __init__(self): self.x = self.y = self.z = 0.0


class _Twist:
    def __init__(self): self.linear = _V(); self.angular = _V()


class _Float64:
    def __init__(self, data=0.0): self.data = data


for name, attrs in (("geometry_msgs", {}), ("geometry_msgs.msg", {"Twist": _Twist}), ("std_msgs", {}), ("std_msgs.msg", {"Float64": _Float64})):
    if name not in sys.modules:
        m = types.ModuleType(name); [setattr(m, k, v) for k, v in attrs.items()]; sys.modules[name] = m

import objectnav_evaluator.executor as ex   # noqa: E402

GO2 = dict(done_tol=0.015, v_floor=0.10, rot_tol_deg=1.0, w_floor=0.2, stall_block_time=1.0, turn_stall_time=1.0, v=0.35, w=0.8,
           release=dict(tol_xy=0.02, tol_yaw=math.radians(1.5), max_time=2.5, v_min=0.10, v_max=0.2, w_min=0.2))


class Plant:
    """Holonomic body integrating the last published Twist; dead band on |v| and |w|; a wall ahead (x_wall) with the driver's rule:
    forward motion is refused while the free distance ahead of the front (front 0.35 m) is below 0.30 m."""
    def __init__(self, dead_v=0.0, dead_w=0.0, x_wall=None):
        self.x = self.y = self.yaw = 0.0; self.t = 0.0; self.cmd = _Twist(); self.dead_v, self.dead_w, self.x_wall = dead_v, dead_w, x_wall

    def contact(self):
        return self.x_wall is not None and (self.x_wall - (self.x + 0.35)) < 0.30

    def step(self, dt):
        vx, vy, w = self.cmd.linear.x, self.cmd.linear.y, self.cmd.angular.z
        if abs(vx) < self.dead_v: vx = 0.0
        if abs(vy) < self.dead_v: vy = 0.0
        if abs(w) < self.dead_w: w = 0.0
        if self.contact() and vx > 0: vx = 0.0
        c, s = math.cos(self.yaw), math.sin(self.yaw)
        self.x += (c * vx - s * vy) * dt; self.y += (s * vx + c * vy) * dt; self.yaw += w * dt; self.t += dt


def make(plant, **kw):
    class Pub:
        def publish(self, m):
            if isinstance(m, _Twist): plant.cmd = m
    class FakeNode:
        def create_publisher(self, *a, **k): return Pub()
    ex.time = types.SimpleNamespace(time=lambda: plant.t, sleep=lambda s: None)
    e = ex.Executor(FakeNode(), lambda: (plant.x, plant.y, plant.yaw), plant.contact, lambda: 0.0, block_mode="progress", **kw)
    e._spin = plant.step
    return e


def test_simulator_defaults_unchanged():
    p = Plant(); e = make(p)
    r = e.execute(ex.MOVE_FORWARD)
    assert abs(r["achieved"] - 0.25) <= 0.004 and not r["collided"]
    r = e.execute(ex.TURN_LEFT)
    assert abs(math.degrees(r["achieved"]) - 30.0) <= 0.3
    assert (e.done_tol, e.v_floor, round(math.degrees(e.rot_tol), 6), e.w_floor, e.settle_s) == (0.004, 0.06, 0.3, 0.12, 0.10)


def test_defaults_get_stuck_with_a_dead_band():
    p = Plant(dead_v=0.08, dead_w=0.15); e = make(p)
    r = e.execute(ex.MOVE_FORWARD)
    assert r["achieved"] < 0.25 - 0.004 and r["duration"] >= 8.0      # stuck short of the target until the timeout


def test_go2_settings_complete_moves_with_a_dead_band():
    p = Plant(dead_v=0.08, dead_w=0.15); e = make(p, **GO2)
    r = e.execute(ex.MOVE_FORWARD)
    assert abs(r["achieved"] - 0.25) <= 0.015 and r["duration"] < 2.0
    r = e.execute(ex.TURN_RIGHT)
    assert abs(math.degrees(r["achieved"]) + 30.0) <= 1.0 and r["duration"] < 2.0


def test_go2_blocked_forward_steps_back():
    p = Plant(dead_v=0.08, dead_w=0.15, x_wall=0.75); e = make(p, **GO2)   # free distance at the start 0.40 m: blocked after ~0.10 m
    r = e.execute(ex.MOVE_FORWARD)
    assert r["collided"] and math.hypot(p.x, p.y) <= 0.02              # back at the pre-action pose
    assert e.stats["blocked_forward"] == 1 and e.stats.get("releases", 0) == 1


def test_go2_no_response_counts_as_blocked():
    p = Plant(dead_v=10.0); e = make(p, **GO2)                          # the robot ignores every command
    r = e.execute(ex.MOVE_FORWARD)
    assert r["collided"] and r["achieved"] == 0.0 and e.stats.get("stall_blocks", 0) == 1 and r["duration"] < 4.0
