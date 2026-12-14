"""Closed-loop execution of Habitat's discrete actions in Gazebo (no sliding: contact stops motion), on the hovering HabitatBot
(holonomic) or a wheeled diff-drive robot (TurtleBot 4, kinematics='diffdrive')."""
import math, time
from geometry_msgs.msg import Twist
from std_msgs.msg import Float64

# ApexNav planner action indices (exploration_fsm.h): STOP, MOVE_FORWARD, TURN_LEFT, TURN_RIGHT, TURN_DOWN, TURN_UP
STOP, MOVE_FORWARD, TURN_LEFT, TURN_RIGHT, TURN_DOWN, TURN_UP = range(6)
NAMES = ["stop", "move_forward", "turn_left", "turn_right", "look_down", "look_up"]


def wrap(a):
    return (a + math.pi) % (2 * math.pi) - math.pi


class Executor:
    def __init__(self, node, pose_fn, contact_fn, tilt_fn, cmd_topic="/habitatbot/cmd_vel", tilt_topic="/habitatbot/camera_tilt/cmd_pos",
                 forward=0.25, turn_deg=30.0, tilt_deg=30.0, v=0.5, w=1.2, rate_hz=25.0, timeout=8.0, block_mode="contact",
                 stall_time=0.15, stall_dist=0.005, attitude_fn=None, k_att=4.0, k_z=3.0, kinematics="holonomic", hazard_fn=None,
                 done_tol=0.004, v_floor=0.06, rot_tol_deg=0.3, w_floor=0.12, settle_s=0.10, release=None,
                 stall_block_time=None, turn_stall_time=None):
        """block_mode: 'contact'  = abort a MOVE_FORWARD on the first contact-sensor report (original behaviour; a body resting
                                    against a wall after one bump then reports 0.000 m for every later forward in any heading);
                       'progress' = abort only when a contact coincides with no forward progress (< stall_dist over stall_time),
                                    i.e. Habitat's no-sliding semantics: a resting side/back contact does not veto moving away."""
        # kinematics: 'holonomic' = HabitatBot (hovering, model-level velocity control, may move sideways while releasing);
        #             'diffdrive' = wheeled robot under gravity (TurtleBot 4, condition C4): only linear.x / angular.z exist, no
        #                           attitude/height hold, and a blocked move is undone by reversing straight, then turning back.
        self.kinematics = kinematics
        # hazard_fn() -> current body tilt (rad, max of |roll|, |pitch|) of a wheeled robot. During a forward, a tilt that rises
        # by > 0.12 rad above its value at the start of the move and exceeds 0.2 rad is a hazard (the Create 3's tilt / wheel-drop
        # handling): the move is treated as blocked and undone. A static lean (robot spawned straddling a floor edge) is not.
        self.hazard_fn = hazard_fn
        self.n = node; self.pose = pose_fn; self.contact = contact_fn; self.tilt = tilt_fn
        self.block_mode = block_mode; self.stall_time = stall_time; self.stall_dist = stall_dist
        # attitude/height hold: the hovering zero-gravity body is only velocity-controlled in x/yaw; contact impulses tilt it and
        # it can ride up walls (pitch 76 deg after 18 blocked pushes, 2026-09-15). attitude_fn() -> (roll, pitch, z) lets _cmd add
        # corrective body-frame angular x/y and linear z velocities so the body behaves like Habitat's upright cylinder.
        self.attitude = attitude_fn; self.k_att = k_att; self.k_z = k_z; self.z_ref = None
        self.pub = node.create_publisher(Twist, cmd_topic, 10)
        self.tilt_pub = node.create_publisher(Float64, tilt_topic, 10)
        self.forward = forward; self.turn = math.radians(turn_deg); self.tilt_step = math.radians(tilt_deg)
        self.v = v; self.w = w; self.dt = 1.0 / rate_hz; self.timeout = timeout
        self.tilt_target = 0.0
        # Tolerances and speed floors. The defaults are the simulator values used for every Habitat/Gazebo result; a legged robot
        # (real Go2) needs looser ones: centimetre-level odometry noise and a velocity dead band (gazebo_track/real_go2).
        # release: overrides for _release(); stall_block_time: a forward without progress for this long is blocked even without
        # contact (robot not responding); turn_stall_time: a turn without progress for this long ends (holonomic bodies too).
        self.done_tol = float(done_tol); self.v_floor = float(v_floor); self.rot_tol = math.radians(rot_tol_deg); self.w_floor = float(w_floor)
        self.settle_s = float(settle_s); self.release_kw = dict(release or {}); self.stall_block_time = stall_block_time; self.turn_stall_time = turn_stall_time
        self.stats = {"collisions": 0, "blocked_forward": 0, "path_length": 0.0, "rot_equiv_steps": 0.0}

    def _spin(self, dt):
        import rclpy
        rclpy.spin_once(self.n, timeout_sec=dt)

    def set_z_ref(self, z):
        """Height the body should hold: the navmesh floor height under/ahead of the robot (Habitat's agent follows the navmesh
        height; a hovering body that keeps its spawn height treats a 10 cm floor step as a wall — seen on scenes 00800/00802)."""
        self.z_ref = float(z)

    def settle_z(self, tol=0.01, max_t=0.6):
        """Let the height hold move the body to z_ref before the next planar command (steps up/down)."""
        if self.attitude is None or self.z_ref is None:
            return
        deadline = time.time() + max_t
        while time.time() < deadline:
            if abs(self.attitude()[2] - self.z_ref) < tol:
                break
            self._cmd(0.0, 0.0); self._spin(self.dt)

    def _cmd(self, v, w, vy=0.0):
        if self.kinematics == "diffdrive":
            vy = 0.0
        t = Twist(); t.linear.x = float(v); t.linear.y = float(vy); t.angular.z = float(w)
        if self.attitude is not None:
            roll, pitch, z = self.attitude()
            t.angular.x = float(max(-1.5, min(1.5, -self.k_att * roll)))
            t.angular.y = float(max(-1.5, min(1.5, -self.k_att * pitch)))
            if self.z_ref is not None:
                t.linear.z = float(max(-0.5, min(0.5, -self.k_z * (z - self.z_ref))))
        self.pub.publish(t)

    def reset(self):
        self.tilt_target = 0.0; self.tilt_pub.publish(Float64(data=0.0)); self._cmd(0, 0)
        self.stats = {"collisions": 0, "blocked_forward": 0, "path_length": 0.0, "rot_equiv_steps": 0.0}

    def execute(self, action):
        """Blocking. Returns dict(action, achieved, collided, duration)."""
        t0 = time.time()
        if action == MOVE_FORWARD:
            res = self._drive(self.forward)
        elif action in (TURN_LEFT, TURN_RIGHT):
            res = self._rotate(self.turn if action == TURN_LEFT else -self.turn)
        elif action in (TURN_DOWN, TURN_UP):
            res = self._tilt(self.tilt_step if action == TURN_DOWN else -self.tilt_step)
        else:
            res = {"achieved": 0.0, "collided": False}
        self._cmd(0, 0); self._settle(self.settle_s)
        res.update(action=NAMES[action] if 0 <= action < 6 else str(action), duration=time.time() - t0)
        return res

    def _settle(self, s):
        end = time.time() + s
        while time.time() < end:
            self._cmd(0, 0); self._spin(self.dt)

    def _drive(self, dist):
        start = self.pose(); collided = False; traveled = 0.0; deadline = time.time() + self.timeout
        tilt0 = self.hazard_fn() if self.hazard_fn is not None else 0.0
        t_mark = time.time(); d_mark = 0.0; touched = False
        while time.time() < deadline:
            p = self.pose()
            traveled = math.hypot(p[0] - start[0], p[1] - start[1])
            if traveled >= dist - self.done_tol:
                break
            c = self.contact()
            if self.hazard_fn is not None and (lambda tl: tl > 0.2 and tl - tilt0 > 0.12)(self.hazard_fn()):
                collided = True; touched = True; self.stats["collisions"] += 1; self.stats["hazards"] = self.stats.get("hazards", 0) + 1; break
            if self.block_mode == "contact":
                if c:
                    collided = True; self.stats["collisions"] += 1; break
            else:
                touched = touched or c
                if traveled - d_mark >= self.stall_dist:            # still progressing -> reset the stall window
                    t_mark = time.time(); d_mark = traveled
                elif touched and time.time() - t_mark >= self.stall_time:   # in contact and not progressing -> blocked
                    collided = True; self.stats["collisions"] += 1; break
                elif self.stall_block_time is not None and time.time() - t_mark >= self.stall_block_time:   # no progress, no contact
                    collided = True; self.stats["collisions"] += 1; self.stats["stall_blocks"] = self.stats.get("stall_blocks", 0) + 1; break
            # slow down near the target for a clean stop
            self._cmd(min(self.v, max(self.v_floor, 2.5 * (dist - traveled))), 0.0); self._spin(self.dt)
        if self.block_mode != "contact" and touched and not collided:
            collided = True; self.stats["collisions"] += 1                    # grazing contact, move completed (Habitat would count a collision)
        if self.block_mode != "contact" and collided and traveled < dist - self.done_tol:
            (self._release_dd(start) if self.kinematics == "diffdrive" else self._release(start, **self.release_kw))                                              # undo the contact creep so repeated blocked moves cannot tunnel
            p = self.pose(); traveled = math.hypot(p[0] - start[0], p[1] - start[1])
        if traveled < 0.05:
            self.stats["blocked_forward"] += 1
        self.stats["path_length"] += traveled
        return {"achieved": traveled, "collided": collided}

    def _release(self, start, tol_xy=0.004, tol_yaw=math.radians(0.5), max_time=1.5, gain=6.0, v_min=0.05, v_max=0.3, w_min=0.15, w_max=1.0):
        """After a blocked MOVE_FORWARD: return to the pre-action pose (x, y, yaw) — Habitat's no-sliding semantics ("a blocked
        move changes nothing"). Uses the hovering body's holonomic velocity command (linear x/y + yaw); also undoes the contact
        creep and the yaw drift that pushing against a wall induces, so repeated blocked commands cannot tunnel or spin.
        Proportional control with a speed floor so small residuals are removed within the time budget."""
        deadline = time.time() + max_time
        while time.time() < deadline:
            x, y, yaw = self.pose()
            ex, ey = start[0] - x, start[1] - y; eyaw = wrap(start[2] - yaw); e = math.hypot(ex, ey)
            if e < tol_xy and abs(eyaw) < tol_yaw:
                break
            c, s_ = math.cos(yaw), math.sin(yaw)
            bx, by = c * ex + s_ * ey, -s_ * ex + c * ey                 # error in the body frame
            speed = min(v_max, max(v_min, gain * e)) if e >= tol_xy else 0.0
            vx, vy = (speed * bx / e, speed * by / e) if e >= tol_xy else (0.0, 0.0)
            wz = math.copysign(min(w_max, max(w_min, gain * abs(eyaw))), eyaw) if abs(eyaw) >= tol_yaw else 0.0
            self._cmd(vx, wz, vy=vy); self._spin(self.dt)
        self._cmd(0.0, 0.0); self.stats["releases"] = self.stats.get("releases", 0) + 1

    def _release_dd(self, start, tol_xy=0.01, tol_yaw=math.radians(1.0), max_time=4.0, v_min=0.04, v_max=0.2, w_min=0.15, w_max=1.0, gain=4.0):
        """Diff-drive version of _release: a wheeled base cannot move sideways, but a blocked forward was a straight move, so
        reversing along the current heading brings it back to the start position; then rotate in place to the start yaw."""
        deadline = time.time() + max_time
        while time.time() < deadline:                        # 1. reverse until the start point is no longer behind the body
            x, y, yaw = self.pose(); ex, ey = start[0] - x, start[1] - y
            along = math.cos(yaw) * ex + math.sin(yaw) * ey   # < 0: the start point is behind
            if math.hypot(ex, ey) < tol_xy or along > -tol_xy / 2:
                break
            self._cmd(-min(v_max, max(v_min, gain * abs(along))), 0.0); self._spin(self.dt)
        self._cmd(0.0, 0.0)
        while time.time() < deadline:                        # 2. turn back to the start yaw
            eyaw = wrap(start[2] - self.pose()[2])
            if abs(eyaw) < tol_yaw:
                break
            self._cmd(0.0, math.copysign(min(w_max, max(w_min, gain * abs(eyaw))), eyaw)); self._spin(self.dt)
        self._cmd(0.0, 0.0); self.stats["releases"] = self.stats.get("releases", 0) + 1

    def _rotate(self, angle):
        start_yaw = self.pose()[2]; turned = 0.0; sign = 1.0 if angle > 0 else -1.0; deadline = time.time() + self.timeout
        stall_ref, stall_t = 0.0, time.time(); stalled = False
        while time.time() < deadline:
            turned = wrap(self.pose()[2] - start_yaw)
            remaining = abs(angle) - sign * turned
            if remaining <= self.rot_tol:
                break
            if self.kinematics == "diffdrive" or self.turn_stall_time is not None:   # pinned base: no rotation progress -> stop trying
                if abs(turned - stall_ref) > math.radians(0.5): stall_ref, stall_t = turned, time.time()
                elif time.time() - stall_t > (1.0 if self.turn_stall_time is None else float(self.turn_stall_time)):
                    self.stats["turn_stalls"] = self.stats.get("turn_stalls", 0) + 1; stalled = True; break
            self._cmd(0.0, sign * min(self.w, max(self.w_floor, 3.0 * remaining))); self._spin(self.dt)
        if self.kinematics == "diffdrive" and not stalled:   # a wheeled base coasts past the target: settle, then correct
            self._settle(0.3); deadline = time.time() + 2.0
            while time.time() < deadline:
                err = sign * abs(angle) - wrap(self.pose()[2] - start_yaw)
                if abs(err) <= math.radians(1.0):
                    break
                self._cmd(0.0, math.copysign(min(0.4, max(0.12, 2.0 * abs(err))), err)); self._spin(self.dt)
            self._cmd(0.0, 0.0); turned = wrap(self.pose()[2] - start_yaw)
        self.stats["rot_equiv_steps"] += abs(turned) / self.turn
        return {"achieved": turned, "collided": False}

    def _tilt(self, delta):
        self.tilt_target = max(-1.0, min(1.0, self.tilt_target + delta))
        self.tilt_pub.publish(Float64(data=float(self.tilt_target)))
        deadline = time.time() + 2.5
        while time.time() < deadline:
            if abs(self.tilt() - self.tilt_target) < math.radians(1.5):
                break
            self._spin(self.dt)
        return {"achieved": self.tilt_target, "collided": False}
