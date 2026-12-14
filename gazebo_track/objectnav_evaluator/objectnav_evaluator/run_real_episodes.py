#!/usr/bin/env python3
"""Episode runner for the real-robot check on a Unitree Go2: the Habitat side of ApexNav's handshake, on a real floor.

  PYTHONPATH=gazebo_track/objectnav_evaluator python3 -m objectnav_evaluator.run_real_episodes --ros-args \
      -p episodes:=gazebo_track/real_go2/episodes.json -p out_dir:=logs/real/go2 -p bridge_cmd:="<command with {mode}>"

Same handshake as run_episodes.py (Gazebo): /habitat/state READY -> trigger -> {/habitat/plan_action -> ACTION_EXEC ->
execute -> /evaluator/observe -> wait for the first perception result -> ACTION_FINISH} until STOP or the step budget.
What differs on the real robot:
- every episode runs in both conditions, R1 (one observation per action: bridge publish_mode per_step) and R2 (4 Hz stream:
  continuous), R1 first on odd list positions, R2 first on even ones; the runner starts the bridge itself in the right mode
  for each run (bridge_cmd), so a condition can never be mixed up by hand;
- the operator places the robot on the episode's tape mark (no teleport); the episode origin is the odometry pose at the start;
- motion uses the study's final executor contract (executor.py: block_mode progress, holonomic step back) on /cmd_vel for
  go2_driver.py; "contact" is /go2/obstacle_ahead (an L1 return closer than 0.30 m ahead, proximity.py);
- the two tilt actions of ApexNav's opening scan are no-ops (fixed RealSense), identically in both conditions;
- the operator enters the outcome: distance to the nearest instance of the target category and whether it is visible in the
  last frame (real_metrics.py, 1.0 m rule). Typing "a" + Enter during a run aborts it (safety stop, a failure);
- blind operator (blind:=true, default): the screen names a run "run 1/2" or "run 2/2", never its condition; the frames of
  each run (every 10th action and the STOP frame) go to <out_dir>/frames/<episode>_run<k>/, and the prompt shows the last one;
- perception results (one per processed frame and branch: BLIP-2 value, detection) are counted from READY to the end of the
  run (perc_results) and after the bridge has stopped (perc_results_drain = backlog); perc_per_action (detections per
  action) is the manipulation check of R2;
- validity rule of the protocol: a run with invalid_timeouts (3) or more perception timeouts is invalid; its record moves to
  <out_dir>/<condition>/invalid/ and the run is repeated at once; a second invalid run is kept and its pair is excluded.
Records: <out_dir>/<condition>/ep_<index>_id<id>_<category>.json, in the format of the simulator records plus the real fields.
"""
import json, math, os, select, shlex, signal, struct, subprocess, sys, time, zlib
import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy, HistoryPolicy, DurabilityPolicy
from rcl_interfaces.msg import ParameterDescriptor
from std_msgs.msg import Int32, String, Float64, Bool
from geometry_msgs.msg import PoseStamped, Pose, Point, Quaternion
from nav_msgs.msg import Odometry
from sensor_msgs.msg import Image
from plan_env.msg import MultipleMasksWithConfidence
from .executor import Executor, STOP, TURN_DOWN, TURN_UP
from .real_metrics import real_success, real_spl, real_soft_spl, outcome, MODE, order_for

ROS_INIT, ROS_WAIT_TRIGGER, ROS_PLAN_ACTION, ROS_WAIT_ACTION_FINISH, ROS_PUB_ACTION, ROS_FINISH = range(6)
HAB_READY, HAB_ACTION_EXEC, HAB_ACTION_FINISH, HAB_EPISODE_FINISH = range(4)
RELIABLE = QoSProfile(reliability=ReliabilityPolicy.RELIABLE, history=HistoryPolicy.KEEP_LAST, depth=10)
SENSOR = QoSProfile(reliability=ReliabilityPolicy.BEST_EFFORT, history=HistoryPolicy.KEEP_LAST, depth=5)
LATCHED = QoSProfile(reliability=ReliabilityPolicy.RELIABLE, history=HistoryPolicy.KEEP_LAST, depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)


def yaw_of(q):
    return math.atan2(2.0 * (q.w * q.z + q.x * q.y), 1.0 - 2.0 * (q.y * q.y + q.z * q.z))


class RealRunner(Node):
    def __init__(self):
        super().__init__("objectnav_evaluator_real")
        for k, v in dict(episodes="", out_dir="/tmp/real_eval", max_steps=500, episode_wall_timeout=1500.0, sync_perception=True,
                         sync_all=False, perception_timeout=15.0, success_radius=1.0, v=0.35, w=0.8, frame_every=10, episode_ids="",
                         conditions="R1,R2", bridge_cmd="", interactive=True, auto_result="", agent="apexnav", obstacle_stale=0.3,
                         blind=True,   # operator output names the run "run 1/2 | 2/2", never the condition (records keep it)
                         # Go2 executor settings (pilot-tuned; the simulator defaults stall on a legged robot: real_go2/tests/test_executor_sim.py)
                         done_tol=0.015, v_floor=0.10, rot_tol_deg=1.0, w_floor=0.2, stall_block_time=1.0, turn_stall_time=1.0,
                         release_tol_xy=0.02, release_tol_yaw_deg=1.5, release_max_time=2.5, release_v_min=0.10, release_v_max=0.2,
                         settle_v=0.02, settle_w=0.05, settle_hold=0.2, settle_max=1.0, drain_quiet=3.0, drain_max=60.0,
                         invalid_timeouts=3).items():   # protocol: a run with this many perception timeouts is invalid, rerun once
            self.declare_parameter(k, v, ParameterDescriptor(dynamic_typing=True))
        g = lambda k: self.get_parameter(k).value
        self.episodes_file = str(g("episodes")); self.out_dir = str(g("out_dir")); self.max_steps = int(g("max_steps"))
        self.wall_timeout = float(g("episode_wall_timeout")); self.sync = str(g("sync_perception")).lower() not in ("false", "0")
        self.sync_all = str(g("sync_all")).lower() in ("true", "1"); self.perc_timeout = float(g("perception_timeout"))
        self.radius = float(g("success_radius")); self.frame_every = int(g("frame_every")); self.bridge_cmd = str(g("bridge_cmd"))
        self.only = [int(x) for x in str(g("episode_ids")).split(",") if x.strip()]
        self.conditions = [c.strip() for c in str(g("conditions")).split(",") if c.strip()]
        assert all(c in MODE for c in self.conditions), self.conditions
        self.interactive = str(g("interactive")).lower() not in ("false", "0") and sys.stdin.isatty()
        self.auto_result = str(g("auto_result")); self.obst_stale = float(g("obstacle_stale")); self.agent = str(g("agent"))
        self.blind = str(g("blind")).lower() not in ("false", "0"); self.tag = ""; self.k = 1; self.last_frame = None
        self.invalid_timeouts = int(g("invalid_timeouts"))
        self.n_perc = {"cos": 0, "cld": 0}   # perception results received (one per processed frame and branch: BLIP-2 value, detection)

        self.odom = None; self.t_odom = 0.0; self.obst = True; self.t_obst = -1e9; self.twist = (0.0, 0.0); self.emerg = False; self.n_emerg = 0
        self.plan_action = None; self.ros_state = None; self.expl_state = 0; self.expl_result = 0
        self.last_cloud_t = 0.0; self.last_cos_t = 0.0; self.last_cld_t = 0.0
        self.last_rgb = None; self.rgb_n = 0; self.rgb_distinct = 0; self.rgb_last_h = None; self.bridge = None
        self.create_subscription(Image, "/habitat/camera_rgb", self.on_rgb, SENSOR)
        self.create_subscription(Odometry, "/go2/odom", self.on_odom, SENSOR)
        self.create_subscription(Bool, "/go2/obstacle_ahead", self.on_obst, 10)
        self.create_subscription(Bool, "/go2/emergency", self.on_emerg, 10)
        self.pub_arm = self.create_publisher(Bool, "/operator/arm", LATCHED)
        self.create_subscription(Int32, "/habitat/plan_action", lambda m: setattr(self, "plan_action", m.data), RELIABLE)
        self.create_subscription(Int32, "/ros/state", lambda m: setattr(self, "ros_state", m.data), RELIABLE)
        self.create_subscription(Int32, "/ros/expl_state", lambda m: setattr(self, "expl_state", m.data), RELIABLE)
        self.create_subscription(Int32, "/ros/expl_result", lambda m: setattr(self, "expl_result", m.data), RELIABLE)
        self.create_subscription(MultipleMasksWithConfidence, "/detector/clouds_with_scores", lambda m: self._perc("cld"), RELIABLE)
        self.create_subscription(Float64, "/blip2/cosine_score", lambda m: self._perc("cos"), RELIABLE)
        self.create_subscription(Int32, "/agent/observed", lambda m: setattr(self, "last_cloud_t", time.time()), RELIABLE)
        self.pub_state = self.create_publisher(Int32, "/habitat/state", RELIABLE)
        self.pub_observe = self.create_publisher(Int32, "/evaluator/observe", RELIABLE)
        self.pub_trigger = self.create_publisher(PoseStamped, "/move_base_simple/goal", RELIABLE)
        self.pub_label = self.create_publisher(String, "/detector/label", LATCHED)
        self.pub_origin = self.create_publisher(PoseStamped, "/evaluator/episode_origin", LATCHED)
        self.exe_kw = dict(v=float(g("v")), w=float(g("w")), timeout=8.0, done_tol=float(g("done_tol")), v_floor=float(g("v_floor")),
                           rot_tol_deg=float(g("rot_tol_deg")), w_floor=float(g("w_floor")), stall_block_time=float(g("stall_block_time")),
                           turn_stall_time=float(g("turn_stall_time")), settle_s=0.0,
                           release=dict(tol_xy=float(g("release_tol_xy")), tol_yaw=math.radians(float(g("release_tol_yaw_deg"))),
                                        max_time=float(g("release_max_time")), v_min=float(g("release_v_min")), v_max=float(g("release_v_max"))))
        self.exe = Executor(self, self.pose2d, self.contact, self.tilt_now, cmd_topic="/cmd_vel", tilt_topic="/go2/camera_tilt/cmd_pos",
                            block_mode="progress", kinematics="holonomic", **self.exe_kw)
        self.settle = tuple(float(g(k)) for k in ("settle_v", "settle_w", "settle_hold", "settle_max"))
        self.drain = (float(g("drain_quiet")), float(g("drain_max")))
        self.get_logger().info(f"real runner: conditions {self.conditions}, v={g('v')} w={g('w')}, radius {self.radius} m, "
                               f"interactive={self.interactive}, bridge_cmd={'set' if self.bridge_cmd else 'external bridge'}")

    # ---------------------------------------------------------------- callbacks and helpers
    def _perc(self, kind):
        t = time.time(); self.last_cloud_t = t; self.n_perc[kind] += 1
        if kind == "cld": self.last_cld_t = t
        else: self.last_cos_t = t

    def on_rgb(self, m):
        self.last_rgb = m; self.rgb_n += 1
        h = zlib.crc32(bytes(m.data[::1013]))
        if h != self.rgb_last_h:
            self.rgb_distinct += 1; self.rgb_last_h = h

    def on_odom(self, m):
        p = m.pose.pose.position; self.odom = (p.x, p.y, p.z, yaw_of(m.pose.pose.orientation)); self.t_odom = time.time()
        t = m.twist.twist; self.twist = (math.hypot(t.linear.x, t.linear.y), abs(t.angular.z))

    def on_emerg(self, m):
        if m.data and not self.emerg:
            self.n_emerg += 1
        self.emerg = bool(m.data)

    def settle_still(self):
        """Wait until the body stands still (odometry twist below settle_v / settle_w for settle_hold s, at most settle_max s), so the
        observation after an action is not taken in the gait's sway. Returns the time waited."""
        v_th, w_th, hold, t_max = self.settle; t0 = time.time(); t_still = None
        while time.time() - t0 < t_max:
            self.spin(0.02)
            if self.twist[0] < v_th and self.twist[1] < w_th:
                t_still = t_still or time.time()
                if time.time() - t_still >= hold:
                    break
            else:
                t_still = None
        return time.time() - t0

    def drain_perception(self):
        """After the bridge has stopped: wait until no perception result has arrived for drain_quiet s (the shim of the perception
        node queues every frame without limit, so a link that cannot keep up with the stream leaves a backlog). Returns the time."""
        quiet, t_max = self.drain; t0 = time.time()
        self.wait_until(lambda: time.time() - max(self.last_cloud_t, t0) >= quiet, t_max)
        return time.time() - t0

    def on_obst(self, m):
        self.obst = bool(m.data); self.t_obst = time.time()

    def pose2d(self):
        return (self.odom[0], self.odom[1], self.odom[3]) if self.odom else (0.0, 0.0, 0.0)

    def contact(self):
        return self.obst or (time.time() - self.t_obst) > self.obst_stale     # a silent proximity node blocks forwards (fail-safe)

    def tilt_now(self):
        return self.exe.tilt_target

    def spin(self, dt=0.02):
        rclpy.spin_once(self, timeout_sec=dt)

    def wait_until(self, pred, timeout, dt=0.02):
        end = time.time() + timeout
        while time.time() < end:
            if pred(): return True
            self.spin(dt)
        return pred()

    def ask(self, text, default):
        if not self.interactive:
            return default
        self.exe._cmd(0.0, 0.0)
        try:
            return input(text).strip() or default
        except EOFError:
            return default

    def abort_requested(self):
        if not self.interactive:
            return False
        r, _, _ = select.select([sys.stdin], [], [], 0.0)
        return bool(r) and sys.stdin.readline().strip().lower().startswith("a")

    def start_bridge(self, condition, log_path):
        if not self.bridge_cmd:
            return
        cmd = self.bridge_cmd.format(mode=MODE[condition])
        self.bridge_log = open(log_path, "a")
        self.bridge = subprocess.Popen(shlex.split(cmd), stdout=self.bridge_log, stderr=subprocess.STDOUT, start_new_session=True)
        self.get_logger().info(f"bridge started for {self.tag}, pid {self.bridge.pid}")
        self.wait_until(lambda: False, 3.0)

    def stop_bridge(self):
        if self.bridge is None:
            return
        try:
            os.killpg(self.bridge.pid, signal.SIGINT); self.bridge.wait(timeout=5)
        except Exception:
            os.killpg(self.bridge.pid, signal.SIGKILL)
        self.bridge = None; self.bridge_log.close()

    def save_frame(self, d, step):
        try:
            import numpy as np
            os.makedirs(d, exist_ok=True); m = self.last_rgb
            arr = np.frombuffer(m.data, np.uint8).reshape(m.height, m.width, -1)[:, :, :3]
            raw = b"".join(b"\x00" + arr[i].tobytes() for i in range(m.height))
            def chunk(t, dd): return struct.pack(">I", len(dd)) + t + dd + struct.pack(">I", zlib.crc32(t + dd) & 0xffffffff)
            ihdr = struct.pack(">IIBBBBB", m.width, m.height, 8, 2, 0, 0, 0)
            self.last_frame = os.path.relpath(os.path.join(d, f"step_{step:03d}.png"))
            open(self.last_frame, "wb").write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(raw, 3)) + chunk(b"IEND", b""))
        except Exception as e:
            self.get_logger().warn(f"frame save failed: {e}")

    # ---------------------------------------------------------------- one run
    def run_episode(self, ep, condition, k=1):
        self.tag = f"run {k}/2" if self.blind else f"{condition} ({MODE[condition]})"; self.k = k
        eid = f"{int(ep['index']):03d}_id{ep['episode_id']}_{ep['category']}"
        d_out = os.path.join(self.out_dir, condition); os.makedirs(d_out, exist_ok=True); out = os.path.join(d_out, f"ep_{eid}.json")
        if os.path.exists(out):
            self.get_logger().info(f"{self.tag} of episode {eid} done already, skipping"); return
        print(f"\n=== {self.tag} of episode {eid}: find a {ep['category']}  | start mark {ep.get('start_mark', '?')}"
              f" | shortest path {ep.get('shortest_path_m', '?')} m | {ep.get('notes', '')}")
        if self.ask("Place the robot on the mark facing the arrow, check the scene against the photo, Enter = go, s = skip: ", "").lower() == "s":
            return
        self.start_bridge(condition, os.path.join(d_out, f"bridge_{eid}.log"))
        try:
            return self._run(ep, condition, eid, d_out, out)
        finally:
            self.exe._cmd(0.0, 0.0); self.stop_bridge()

    def _run(self, ep, condition, eid, d_out, out):
        if not self.wait_until(lambda: self.odom is not None and time.time() - self.t_odom < 0.5, 5.0):
            raise RuntimeError("no fresh /go2/odom: is go2_driver.py running?")
        ox, oy, oz, oyaw = self.odom
        o = PoseStamped(); o.header.frame_id = "world"; o.header.stamp = self.get_clock().now().to_msg()
        h = oyaw / 2.0; o.pose = Pose(position=Point(x=ox, y=oy, z=oz), orientation=Quaternion(x=0.0, y=0.0, z=math.sin(h), w=math.cos(h)))
        self.pub_origin.publish(o); self.pub_label.publish(String(data=ep.get("label", ep["category"])))
        self.exe.reset(); self.plan_action = None; self.expl_state = 0; self.expl_result = 0
        self.rgb_n = 0; self.rgb_distinct = 0; self.rgb_last_h = None
        self.wait_until(lambda: self.ros_state is not None, 10.0)
        if self.ros_state not in (ROS_INIT, ROS_WAIT_TRIGGER):
            self.pub_state.publish(Int32(data=HAB_EPISODE_FINISH)); self.wait_until(lambda: self.ros_state in (ROS_INIT, ROS_WAIT_TRIGGER), 20.0)
        time.sleep(1.5); self.spin(0.5)
        t_start = time.time(); steps = 0; stopped = False; aborted = False; actions = []; tilt_noops = 0; sync_state = []
        n0 = dict(self.n_perc); self.last_frame = None
        self.pub_state.publish(Int32(data=HAB_READY)); t_trig = time.time()
        while self.plan_action is None and time.time() - t_trig < 120.0:
            self.pub_label.publish(String(data=ep.get("label", ep["category"])))
            if self.ros_state in (ROS_INIT, ROS_WAIT_TRIGGER):
                self.pub_trigger.publish(PoseStamped())
            self.wait_until(lambda: self.plan_action is not None, 1.0)
        if self.plan_action is None:
            raise RuntimeError(f"planner never produced an action (state {self.ros_state}): check the planner container and the perception node")
        print("running: type a + Enter to abort (safety stop)")
        self.n_emerg = 0; settle_times = []; self.pub_arm.publish(Bool(data=True))
        t_step0 = time.time()
        while steps < self.max_steps and time.time() - t_start < self.wall_timeout:
            if self.abort_requested():
                aborted = True; self.get_logger().warn(f"{self.tag} {eid}: aborted by the operator at step {steps}"); break
            if not self.wait_until(lambda: self.plan_action is not None, 60.0):
                self.get_logger().warn("no plan_action within 60 s; ending the run"); break
            a = self.plan_action; self.plan_action = None
            self.pub_state.publish(Int32(data=HAB_ACTION_EXEC))
            t_wait_plan = time.time() - t_step0 if steps > 0 else 0.0
            if a in (TURN_DOWN, TURN_UP):          # fixed camera: the opening scan's tilt is a no-op in both conditions
                tilt_noops += 1; res = dict(action="look_down" if a == TURN_DOWN else "look_up", achieved=0.0, collided=False, duration=0.0)
            else:
                res = self.exe.execute(a)
            if a not in (STOP, TURN_DOWN, TURN_UP):
                settle_times.append(round(self.settle_still(), 2))
            steps += 1
            self.pub_observe.publish(Int32(data=steps))
            if steps % 20 == 0:
                self.pub_label.publish(String(data=ep.get("label", ep["category"])))
            perc_wait = 0.0
            if a != STOP and self.sync:
                t_after = time.time()
                if self.sync_all: self.wait_until(lambda: self.last_cos_t > t_after and self.last_cld_t > t_after, self.perc_timeout)
                else: self.wait_until(lambda: self.last_cloud_t > t_after, self.perc_timeout)
                perc_wait = time.time() - t_after; sync_state.append([int(self.last_cos_t > t_after), int(self.last_cld_t > t_after)])
            if self.frame_every and (steps % self.frame_every == 1 or a == STOP) and self.last_rgb is not None:
                self.save_frame(os.path.join(self.out_dir, "frames", f"{eid}_run{self.k}"), steps)
            actions.append([a, round(res["achieved"], 3), res["collided"], round(res["duration"], 2), round(perc_wait, 2), round(t_wait_plan, 2)])
            if steps % 5 == 1 or res["collided"]:
                x, y, yaw = self.pose2d()
                self.get_logger().info(f"{self.tag} step {steps:3d} {res['action']:12s} achieved {res['achieved']:.3f} coll={res['collided']} "
                                       f"exec={res['duration']:.1f}s perc={perc_wait:.1f}s plan={t_wait_plan:.1f}s pos=({x - ox:.2f},{y - oy:.2f}) t={time.time() - t_start:.0f}s")
            if a == STOP:
                stopped = True; break
            t_step0 = time.time(); self.pub_state.publish(Int32(data=HAB_ACTION_FINISH))
            if self.ros_state == ROS_FINISH:
                stopped = True; break
        n_run = {k: self.n_perc[k] - n0[k] for k in n0}
        self.exe._cmd(0.0, 0.0); self.wait_until(lambda: False, 0.3); self.pub_arm.publish(Bool(data=False))
        wall = time.time() - t_start
        self.stop_bridge(); drain_s = self.drain_perception()
        n_drain = {k: self.n_perc[k] - n0[k] - n_run[k] for k in n0}
        if drain_s > self.drain[0] + 2.0:
            self.get_logger().warn(f"{self.tag} {eid}: perception backlog drained in {drain_s:.1f} s: the link did not keep up")
        auto = [s.strip() for s in self.auto_result.split(",")] if self.auto_result else ["", "n"]
        d_txt = self.ask(f"Distance (m) from the robot's centre to the nearest {ep['category']} (blank = none in sight): ", auto[0])
        dist = float(d_txt) if d_txt not in ("", "none") else None
        vis = self.ask(f"Is it visible in the last frame ({self.last_frame or 'no frame saved'})? y/n: ", auto[1] if len(auto) > 1 else "n").lower().startswith("y")
        notes = self.ask("Notes (moved furniture, people, network, ...): ", "")
        L = self.exe.stats["path_length"]; geo0 = float(ep.get("shortest_path_m", 0.0) or 0.0)
        success = real_success(stopped, aborted, dist, vis, self.radius)
        x, y, yaw = self.pose2d()
        rec = dict(episode_key=eid, index=ep["index"], episode_id=ep["episode_id"], scene=ep.get("site", "sdu"), category=ep["category"],
                   condition=condition, run_order=self.k, publish_mode=MODE[condition], success=success, spl=real_spl(success, geo0, L) if geo0 else None,
                   soft_spl=real_soft_spl(dist, geo0, L) if geo0 else None, final_distance_m=dist, target_visible=vis, aborted=aborted,
                   outcome=outcome(success, stopped, aborted, steps, self.max_steps), stopped=stopped, steps=steps, path_length=L,
                   shortest_path_m=geo0, collisions=self.exe.stats["collisions"], blocked_forward=self.exe.stats["blocked_forward"],
                   releases=self.exe.stats.get("releases", 0), wall_time=wall, expl_state=self.expl_state, expl_result=self.expl_result,
                   final_pose_rel=[x - ox, y - oy, yaw - oyaw], odom_origin=[ox, oy, oz, oyaw], actions=actions, success_radius=self.radius,
                   rgb_frames=self.rgb_n, rgb_distinct=self.rgb_distinct, frames_per_action=round(self.rgb_n / max(steps, 1), 2),
                   perc_results=n_run, perc_results_drain=n_drain, perc_per_action=round(n_run["cld"] / max(steps, 1), 2), last_frame=self.last_frame,
                   tilt_noops=tilt_noops, perception_timeout=self.perc_timeout, sync_all=self.sync_all, sync_state=sync_state,
                   perc_timeouts=sum(1 for r in actions if r[4] >= self.perc_timeout - 0.05), agent=self.agent, start_mark=ep.get("start_mark"),
                   operator_notes=notes, block_mode="progress", kinematics="holonomic", settle_s=settle_times, drain_s=round(drain_s, 2),
                   emergencies=self.n_emerg, stall_blocks=self.exe.stats.get("stall_blocks", 0), turn_stalls=self.exe.stats.get("turn_stalls", 0),
                   executor={k: v for k, v in self.exe_kw.items() if k != "release"} | {"release": {k: round(v, 4) for k, v in self.exe_kw["release"].items()}})
        status, dest = "done", out
        if rec["perc_timeouts"] >= self.invalid_timeouts:     # protocol validity rule (network): move aside, rerun once
            inv = os.path.join(d_out, "invalid", os.path.basename(out))
            if not os.path.exists(inv):
                status, dest = "rerun", inv; os.makedirs(os.path.dirname(inv), exist_ok=True)
                fr = os.path.join(self.out_dir, "frames", f"{eid}_run{self.k}")
                if os.path.isdir(fr):
                    os.replace(fr, fr + "_invalid")
                    rec["last_frame"] = rec["last_frame"] and rec["last_frame"].replace(f"{eid}_run{self.k}/", f"{eid}_run{self.k}_invalid/")
                self.get_logger().warn(f"{self.tag} {eid}: INVALID run ({rec['perc_timeouts']} perception timeouts): record moved to "
                                       f"invalid/, the run is repeated now")
            else:
                self.get_logger().warn(f"{self.tag} {eid}: second invalid run ({rec['perc_timeouts']} perception timeouts): kept; "
                                       "the analysis excludes this pair")
        rec["invalid"] = rec["perc_timeouts"] >= self.invalid_timeouts
        json.dump(rec, open(dest, "w"), indent=1)
        self.get_logger().info(f"{self.tag} {eid} success={success} outcome={rec['outcome']} dist={dist} visible={vis} steps={steps} "
                               f"L={L:.1f} frames/action={rec['frames_per_action']} t={wall:.0f}s")
        self.pub_state.publish(Int32(data=HAB_EPISODE_FINISH))
        self.wait_until(lambda: self.ros_state in (ROS_INIT, ROS_WAIT_TRIGGER), 20.0)
        return status

    def run(self):
        meta = json.load(open(self.episodes_file)); eps = meta["episodes"]
        if self.only:
            eps = [e for e in eps if int(e["index"]) in self.only]
        self.get_logger().info(f"{len(eps)} episodes from {self.episodes_file}")
        self.wait_until(lambda: self.odom is not None, 10.0)
        for pos, ep in enumerate(meta["episodes"], start=1):   # the position in the full list fixes the order of the conditions
            if ep not in eps:
                continue
            for k, cond in enumerate(order_for(pos), start=1):
                if cond in self.conditions:
                    if self.run_episode(ep, cond, k) == "rerun":     # invalid first attempt: once more, same position in the pair
                        self.run_episode(ep, cond, k)


def main():
    rclpy.init(); n = RealRunner(); code = 0
    try:
        n.run()
    except KeyboardInterrupt:
        pass
    except RuntimeError as e:
        n.get_logger().error(str(e)); code = 3
    finally:
        n.exe._cmd(0.0, 0.0); n.pub_arm.publish(Bool(data=False)); n.stop_bridge()
    n.destroy_node(); rclpy.shutdown(); raise SystemExit(code)


if __name__ == "__main__":
    main()
