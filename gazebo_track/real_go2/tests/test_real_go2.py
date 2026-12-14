"""Unit tests for the real-robot check (pure functions only; no ROS, no robot):  python3 -m pytest gazebo_track/real_go2/tests -q"""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "objectnav_evaluator"))

from proximity import to_base, front_clearance, obstacle_ahead, level, ring_intrusion, LIDAR_XYZ   # noqa: E402
from depth_to_m import depth_mm_to_m                                       # noqa: E402
from go2_driver import shape_command, room_clearance, decide               # noqa: E402
from objectnav_evaluator.real_metrics import real_success, real_spl, real_soft_spl, outcome, MODE, order_for   # noqa: E402


def wall(x, y_span=0.3, z=0.0, n=31):
    return np.array([[x, y, z] for y in np.linspace(-y_span, y_span, n)])


def test_lidar_origin_maps_to_mount_position():
    assert np.allclose(to_base([[0.0, 0.0, 0.0]]), [LIDAR_XYZ])


def test_front_clearance_and_obstacle():
    assert math.isclose(front_clearance(wall(0.55)), 0.20, abs_tol=1e-9)
    assert obstacle_ahead(front_clearance(wall(0.55)), 0.30)
    assert not obstacle_ahead(front_clearance(wall(1.00)), 0.30)


def test_corridor_ignores_points_beside_below_above_and_behind():
    side = wall(0.5) + [0.0, 1.0, 0.0]          # 0.7-1.3 m to the left: outside |y| <= 0.21
    floor = wall(0.5, z=-0.30)                   # floor under the front legs
    high = wall(0.5, z=0.50)                     # a table top above the body
    behind = wall(-0.6)
    for pts in (side, floor, high, behind):
        assert front_clearance(pts) == math.inf
    assert front_clearance(np.zeros((0, 3))) == math.inf


def test_stale_cloud_is_an_obstacle():
    assert obstacle_ahead(math.inf, 0.30, stale=True)


def test_depth_mm_to_m():
    d = depth_mm_to_m(np.array([[0, 1000, 2500]], dtype=np.uint16))
    assert np.isnan(d[0, 0]) and d.dtype == np.float32
    assert np.allclose(d[0, 1:], [1.0, 2.5])


def test_shape_command_caps_and_refuses_forward_only():
    assert shape_command(1.0, 1.0, 5.0, obstacle=False) == (0.35, 0.25, 0.8)
    assert shape_command(0.3, 0.1, 0.2, obstacle=True) == (0.0, 0.1, 0.2)       # forward refused, sideways and turn kept
    assert shape_command(-0.2, 0.0, 0.0, obstacle=True) == (-0.2, 0.0, 0.0)     # stepping back stays possible


def test_room_clearance():
    assert math.isclose(room_clearance(0.0, 0.0, 0.0, half=3.0), 3.0 - 0.35, abs_tol=1e-9)
    assert room_clearance(2.5, 0.0, 0.0, half=3.0) < 0.30                         # facing a wall 0.15 m ahead of the front
    assert room_clearance(2.5, 0.0, math.pi, half=3.0) > 4.0                      # turned away from it


def test_real_metrics():
    assert real_success(True, False, 0.8, True)
    assert not real_success(True, False, 1.2, True)          # too far
    assert not real_success(True, False, 0.5, False)         # target not visible
    assert not real_success(True, True, 0.5, True)           # stopped by the operator
    assert not real_success(False, False, 0.5, True)         # never called STOP
    assert real_spl(True, 5.0, 10.0) == 0.5 and real_spl(False, 5.0, 5.0) == 0.0
    assert math.isclose(real_soft_spl(2.5, 5.0, 5.0), 0.5)
    assert outcome(False, True, False, 80, 500) == "false_positive"
    assert outcome(False, False, False, 500, 500) == "step_budget"
    assert outcome(False, True, True, 40, 500) == "intervention"


def test_counterbalanced_order_and_modes():
    assert [order_for(i) for i in (1, 2, 3, 4)] == [("R1", "R2"), ("R2", "R1"), ("R1", "R2"), ("R2", "R1")]
    assert MODE == {"R1": "per_step", "R2": "continuous"}


def test_level_removes_body_pitch():
    # a wall 1 m ahead seen while the body is pitched nose-down by 5 deg: after levelling it is vertical again
    import proximity as P
    wall_pts = np.array([[1.0, 0.0, z] for z in np.linspace(-0.2, 0.3, 11)])
    pitched = wall_pts @ P.rot_rpy(0.0, math.radians(5), 0.0)          # what a pitched body measures (inverse rotation)
    assert np.allclose(level(pitched, 0.0, math.radians(5)), wall_pts, atol=1e-9)


def test_ring_catches_the_rear_but_not_the_robot_itself():
    assert ring_intrusion(np.array([[-0.50, 0.0, 0.0]]))               # furniture 5 cm behind the self box (turning rear)
    assert ring_intrusion(np.array([[0.0, 0.30, 0.0]]))                # side
    assert not ring_intrusion(np.array([[0.20, 0.10, 0.0]]))           # the robot's own leg (inside the self box)
    assert not ring_intrusion(np.array([[1.20, 0.0, 0.0]]))            # far away
    assert not ring_intrusion(np.array([[-0.50, 0.0, -0.30]]))         # floor


def test_decide_arm_gate_emergency_and_stops():
    caps = dict(v_max=0.35, vy_max=0.25, w_max=0.8)
    assert decide((0.3, 0, 0), 0.05, False, False, False, True, **caps)[0] == "idle"        # unarmed: never touch the robot
    assert decide((0.3, 0, 0), 0.50, True, False, False, True, **caps)[0] == "idle"         # stale command: remote keeps control
    assert decide((0.3, 0, 0), 0.05, True, False, True, True, **caps)[0] == "stop"          # emergency: stop everything
    assert decide((0.3, 0, 0), 0.05, True, False, False, False, **caps)[0] == "stop"        # no odometry
    assert decide((0.0, 0, 0), 0.05, True, False, False, True, **caps)[0] == "stop"         # zero command: StopMove
    assert decide((0.3, 0, 0), 0.05, True, True, False, True, **caps)[0] == "stop"          # forward refused at an obstacle -> zero -> StopMove
    assert decide((0.3, 0, 0.2), 0.05, True, True, False, True, **caps) == ("move", (0.0, 0.0, 0.2))
    assert decide((-0.2, 0, 0), 0.05, True, True, False, True, **caps) == ("move", (-0.2, 0.0, 0.0))
