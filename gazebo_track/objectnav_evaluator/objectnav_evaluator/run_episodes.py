#!/usr/bin/env python3
"""
Episode runner: the Habitat side of ApexNav's handshake, in Gazebo.

  ros2 run objectnav_evaluator run_episodes --ros-args -p episodes:=/data/gazebo/episodes/<scene>.json -p world:=<scene_id> \
      -p out_dir:=/repo/logs/gz/<run> -p max_steps:=500 -p geodesic_url:=http://localhost:8765 -p sync_perception:=true

Per episode: set the robot pose (gz service), publish /evaluator/episode_origin, latch /detector/label, wait for the planner
(/ros/state == WAIT_TRIGGER), publish the trigger, then loop {wait /habitat/plan_action -> ACTION_EXEC -> execute -> ACTION_FINISH}
until STOP or the step budget; compute metrics; publish EPISODE_FINISH; wait for the planner to return to INIT.
Frames: Gazebo world == Habitat scene frame rotated: p_ros = (-z_hab, -x_hab, y_hab)  <=>  p_hab = (-y_ros, z_ros, -x_ros).
"""
import json, math, os, subprocess, time, urllib.request
import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy, HistoryPolicy, DurabilityPolicy
from rcl_interfaces.msg import ParameterDescriptor
from std_msgs.msg import Int32, String, Float64
from geometry_msgs.msg import PoseStamped, Pose, Point, Quaternion
from sensor_msgs.msg import JointState, Image
import struct, zlib
from tf2_msgs.msg import TFMessage
from ros_gz_interfaces.msg import Contacts
from plan_env.msg import MultipleMasksWithConfidence
from tf_transformations import quaternion_from_euler, euler_from_quaternion
from .executor import Executor, STOP, NAMES


class InfraFailure(RuntimeError):
    """Simulator/bridge/planner plumbing is dead (no fresh sensor data or the planner never acts): abort the whole run with
    exit code 3 and no episode record, so the orchestrator can restart the stack and resume from this episode."""

# exploration_fsm.h
ROS_INIT, ROS_WAIT_TRIGGER, ROS_PLAN_ACTION, ROS_WAIT_ACTION_FINISH, ROS_PUB_ACTION, ROS_FINISH = range(6)
HAB_READY, HAB_ACTION_EXEC, HAB_ACTION_FINISH, HAB_EPISODE_FINISH = range(4)

RELIABLE = QoSProfile(reliability=ReliabilityPolicy.RELIABLE, history=HistoryPolicy.KEEP_LAST, depth=10)
SENSOR = QoSProfile(reliability=ReliabilityPolicy.BEST_EFFORT, history=HistoryPolicy.KEEP_LAST, depth=5)
LATCHED = QoSProfile(reliability=ReliabilityPolicy.RELIABLE, history=HistoryPolicy.KEEP_LAST, depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)


def ros2hab(p):
    return [-p[1], p[2], -p[0]]


class Runner(Node):
    def __init__(self):
        super().__init__("objectnav_evaluator")
        for k, v in dict(episodes="", world="", out_dir="/tmp/gz_eval", max_steps=500, success_distance=0.2, geodesic_url="http://localhost:8765",
                         sync_perception=True, perception_timeout=15.0, episode_wall_timeout=1500.0, robot="habitatbot",
                         spawn_z_offset=0.0, episode_ids="", host_repo="/home/ailab/Desktop/habitat_wmNAV/habitat_wmNav", frame_every=10,
                         block_mode="progress", attitude_hold=True).items():
            self.declare_parameter(k, v, ParameterDescriptor(dynamic_typing=True))  # accept 5 or '5' from the CLI
        g = lambda k: self.get_parameter(k).value
        self.episodes_file = g("episodes"); self.world = g("world"); self.out_dir = g("out_dir"); self.max_steps = int(g("max_steps"))
        self.success_distance = float(g("success_distance")); self.geo = g("geodesic_url"); self.sync = bool(g("sync_perception"))
        self.perc_timeout = float(g("perception_timeout")); self.wall_timeout = float(g("episode_wall_timeout")); self.robot = g("robot")
        self.spawn_dz = float(g("spawn_z_offset")); self.only = [int(x) for x in str(g("episode_ids")).split(",") if x.strip()]
        os.makedirs(self.out_dir, exist_ok=True)

        self.gt = None; self.contact_flag = False; self.contact_t = 0.0; self.tilt = 0.0; self.t_gt_wall = 0.0
        self.plan_action = None; self.ros_state = None; self.expl_state = 0; self.expl_result = 0; self.last_cloud_t = 0.0

        self.frame_every = int(g("frame_every")); self.last_rgb = None
        self.rgb_n = 0; self.rgb_distinct = 0; self.rgb_last_h = None   # per-episode RGB validity counters (stale-RGB incident 2026-09-15)
        self.create_subscription(Image, "/habitat/camera_rgb", self.on_rgb, SENSOR)
        self.create_subscription(TFMessage, f"/model/{self.robot}/pose", self.on_gt, SENSOR)
        self.create_subscription(Contacts, f"/{self.robot}/contacts", self.on_contacts, SENSOR)
        self.create_subscription(JointState, f"/{self.robot}/joint_states", self.on_joints, SENSOR)
        self.create_subscription(Int32, "/habitat/plan_action", lambda m: setattr(self, "plan_action", m.data), RELIABLE)
        self.create_subscription(Int32, "/ros/state", lambda m: setattr(self, "ros_state", m.data), RELIABLE)
        self.create_subscription(Int32, "/ros/expl_state", lambda m: setattr(self, "expl_state", m.data), RELIABLE)
        self.create_subscription(Int32, "/ros/expl_result", lambda m: setattr(self, "expl_result", m.data), RELIABLE)
        # "perception processed a new frame" signal: the perception node publishes the BLIP-2 cosine score for every frame it
        # processes, while clouds_with_scores only carries frames with detections
        self.create_subscription(MultipleMasksWithConfidence, "/detector/clouds_with_scores", lambda m: setattr(self, "last_cloud_t", time.time()), RELIABLE)
        self.create_subscription(Float64, "/blip2/cosine_score", lambda m: setattr(self, "last_cloud_t", time.time()), RELIABLE)

        self.pub_state = self.create_publisher(Int32, "/habitat/state", RELIABLE)
        self.pub_observe = self.create_publisher(Int32, "/evaluator/observe", RELIABLE)   # "action executed, observe now" (the bridge's per_step mode releases one observation on it)
        self.pub_trigger = self.create_publisher(PoseStamped, "/move_base_simple/goal", RELIABLE)
        self.pub_label = self.create_publisher(String, "/detector/label", LATCHED)
        self.pub_origin = self.create_publisher(PoseStamped, "/evaluator/episode_origin", LATCHED)
        self.block_mode = str(g("block_mode")); self.gt_rp = (0.0, 0.0)
        self.attitude_hold = str(g("attitude_hold")).lower() not in ("false", "0", "no")   # False = ablation: progress blocking without the attitude/height hold (ride-up)
        self.exe = Executor(self, self.pose2d, self.contact, lambda: self.tilt, block_mode=self.block_mode,
                            attitude_fn=(lambda: (self.gt_rp[0], self.gt_rp[1], self.gt[2] if self.gt else 0.0)) if (self.block_mode != "contact" and self.attitude_hold) else None)
        self.get_logger().info(f"executor block_mode={self.block_mode} attitude_hold={self.attitude_hold}")

    # ---------------------------------------------------------------- callbacks
    def on_rgb(self, m):
        self.last_rgb = m; self.rgb_n += 1
        h = zlib.crc32(bytes(m.data[::1013]))      # cheap content fingerprint (~300 B of a 921 kB image)
        if h != self.rgb_last_h:
            self.rgb_distinct += 1; self.rgb_last_h = h

    def on_gt(self, m):
        for t in m.transforms:
            if t.child_frame_id == self.robot or t.child_frame_id.endswith(self.robot):
                tr, q = t.transform.translation, t.transform.rotation
                e = euler_from_quaternion([q.x, q.y, q.z, q.w])
                self.gt = (tr.x, tr.y, tr.z, e[2]); self.gt_rp = (e[0], e[1]); self.t_gt_wall = time.time()

    def on_contacts(self, m):
        if len(m.contacts) > 0:
            self.contact_flag = True; self.contact_t = time.time()

    def on_joints(self, m):
        if "camera_tilt_joint" in m.name:
            self.tilt = m.position[m.name.index("camera_tilt_joint")]

    def pose2d(self):
        return (self.gt[0], self.gt[1], self.gt[3]) if self.gt else (0.0, 0.0, 0.0)

    def contact(self):
        c = self.contact_flag and (time.time() - self.contact_t) < 0.2
        self.contact_flag = False
        return c

    def spin(self, dt=0.02):
        rclpy.spin_once(self, timeout_sec=dt)

    def wait_until(self, pred, timeout, dt=0.02):
        end = time.time() + timeout
        while time.time() < end:
            if pred(): return True
            self.spin(dt)
        return pred()

    # ---------------------------------------------------------------- gazebo helpers
    def gz_set_pose(self, x, y, z, yaw):
        q = quaternion_from_euler(0, 0, yaw)
        req = f'name: "{self.robot}", position {{x: {x}, y: {y}, z: {z}}}, orientation {{x: {q[0]}, y: {q[1]}, z: {q[2]}, w: {q[3]}}}'
        cmd = ["gz", "service", "-s", f"/world/{self.world}/set_pose", "--reqtype", "gz.msgs.Pose", "--reptype", "gz.msgs.Boolean", "--timeout", "3000", "--req", req]
        r = subprocess.run(cmd, capture_output=True, text=True)
        ok = "true" in r.stdout.lower()
        if not ok: self.get_logger().warn(f"set_pose failed: {r.stdout} {r.stderr}")
        return ok

    def geodesic(self, navmesh, from_ros, to_hab):
        """Geodesic distance from the robot to the nearest goal view point (habitat-lab distance_to_goal). The robot's final
        pose is snapped to the navmesh within 0.2 m like habitat-lab's pathfinder does; a body that physically left the navmesh
        (contact-mode wedges) is snapped again with a 1.0 m radius and flagged, instead of reporting an infinite distance."""
        for snap in (0.2, 1.0):
            body = json.dumps({"navmesh": navmesh, "from_hab": ros2hab(from_ros), "to_hab": to_hab, "snap_radius": snap}).encode()
            try:
                with urllib.request.urlopen(urllib.request.Request(self.geo + "/geodesic", data=body, headers={"Content-Type": "application/json"}), timeout=10) as r:
                    d = json.loads(r.read())
            except Exception as e:
                self.get_logger().error(f"geodesic service error: {e}"); return None, {}
            d["snap_radius"] = snap
            if d.get("distance") is not None:
                if snap > 0.2: self.get_logger().warn(f"final pose off the navmesh: snapped with radius {snap} m")
                return d["distance"], d
        return None, d

    def navmesh_height(self, navmesh, x, y, z_guess):
        """ROS z of the navmesh floor at (x, y), or None if no navigable point within 0.6 m."""
        body = json.dumps({"navmesh": navmesh, "point_hab": ros2hab([x, y, z_guess]), "snap_radius": 0.6}).encode()
        try:
            with urllib.request.urlopen(urllib.request.Request(self.geo + "/snap", data=body, headers={"Content-Type": "application/json"}), timeout=3) as r:
                d = json.loads(r.read())
            if not d.get("navigable"): return None
            return float(d["point"][1])          # habitat y == ROS z
        except Exception:
            return None

    def follow_floor(self, navmesh, action, z_spawn):
        """Habitat's agent rides the navmesh height. Set the executor's height reference to the navmesh floor under the robot
        and, for a forward move, under the target point 0.25 m ahead (the higher of the two, so the body lifts before a step).
        Returns the reference used (or None when the navmesh had no answer and the previous reference is kept)."""
        if self.block_mode == "contact" or self.gt is None:
            return None
        x, y, z, yaw = self.gt
        hs = [self.navmesh_height(navmesh, x, y, z)]
        if action == 1:  # MOVE_FORWARD: look under the body centre after the move and under its front edge (stair risers)
            for d in (0.25, 0.45):
                hs.append(self.navmesh_height(navmesh, x + d * math.cos(yaw), y + d * math.sin(yaw), z))
        hs = [h for h in hs if h is not None and abs(h - z) < 0.6]
        if not hs:
            return None
        z_ref = min(max(hs), z + 0.3); self.exe.set_z_ref(z_ref)   # lift at most 0.3 m per action
        if abs(z_ref - z) > 0.02:
            self.exe.settle_z()
        return z_ref

    # ---------------------------------------------------------------- episode
    def run_episode(self, ep, navmesh):
        eid = f"{ep['index']:03d}_id{ep['episode_id']}_{ep['category']}"; out = os.path.join(self.out_dir, f"ep_{eid}.json")
        if os.path.exists(out):
            self.get_logger().info(f"episode {eid} done already, skipping"); return
        sx, sy, sz = ep["start_position_ros"]; syaw = ep["start_yaw_ros"]
        view_pts = [vp for g in ep["goals"] for vp in g["view_points_hab"]]
        goal_pos_ros = [g["position_ros"] for g in ep["goals"]]

        # reset robot + planner + perception
        self.exe.reset(); self.exe.set_z_ref(sz + self.spawn_dz)
        self.gz_set_pose(sx, sy, sz + self.spawn_dz, syaw); time.sleep(0.5); self.spin(0.3)
        self.gz_set_pose(sx, sy, sz + self.spawn_dz, syaw)
        o = PoseStamped(); o.header.frame_id = "world"; o.header.stamp = self.get_clock().now().to_msg()
        q = quaternion_from_euler(0, 0, syaw); o.pose = Pose(position=Point(x=sx, y=sy, z=sz), orientation=Quaternion(x=q[0], y=q[1], z=q[2], w=q[3]))
        self.pub_origin.publish(o)
        self.pub_label.publish(String(data=ep.get("label", ep["category"])))
        self.plan_action = None; self.expl_state = 0; self.expl_result = 0
        self.rgb_n = 0; self.rgb_distinct = 0; self.rgb_last_h = None
        # planner FSM state is only known once /ros/state has been received; a previous interrupted run can leave the planner
        # mid-episode (PLAN/PUB/WAIT_ACTION_FINISH) -> always reset it with EPISODE_FINISH unless it is already INIT/WAIT_TRIGGER
        self.wait_until(lambda: self.ros_state is not None, 10.0)
        if self.ros_state not in (ROS_INIT, ROS_WAIT_TRIGGER):
            self.get_logger().warn(f"planner state {self.ros_state} at episode start; sending EPISODE_FINISH to reset")
            self.pub_state.publish(Int32(data=HAB_EPISODE_FINISH))
            self.wait_until(lambda: self.ros_state in (ROS_INIT, ROS_WAIT_TRIGGER), 20.0)
        # let perception see the first frames before triggering
        time.sleep(1.5); self.spin(0.5)
        t_start = time.time(); steps = 0; stopped = False; actions = []; floor_dz_max = 0.0
        # Trigger like habitat_evaluation.py does: keep publishing the trigger while the planner is INIT/WAIT_TRIGGER
        # (it needs odom + the perception node's confidence threshold before it accepts a trigger).
        self.pub_state.publish(Int32(data=HAB_READY))
        t_trig = time.time(); last_state = None
        while self.plan_action is None and time.time() - t_trig < 120.0:
            if self.ros_state != last_state:
                self.get_logger().info(f"planner state {self.ros_state}"); last_state = self.ros_state
            # the perception node (via rosbridge, volatile QoS) may have missed the first label publish -> repeat it
            self.pub_label.publish(String(data=ep.get("label", ep["category"])))
            if self.ros_state in (ROS_INIT, ROS_WAIT_TRIGGER):
                self.pub_trigger.publish(PoseStamped())
            self.wait_until(lambda: self.plan_action is not None, 1.0)
        if self.plan_action is None:
            self.spin(0.2); bridge_age = time.time() - self.t_gt_wall
            self.get_logger().error(f"planner never produced an action after trigger (state {self.ros_state}); bridge pose age {bridge_age:.1f} s")
            raise InfraFailure(f"episode {eid}: planner stuck in state {self.ros_state} (bridge pose age {bridge_age:.1f} s)")

        t_step0 = time.time()
        while steps < self.max_steps and time.time() - t_start < self.wall_timeout:
            if not self.wait_until(lambda: self.plan_action is not None, 60.0):
                self.get_logger().warn(f"no plan_action within 60 s (planner state {self.ros_state}); giving up on this episode"); break
            a = self.plan_action; self.plan_action = None
            self.pub_state.publish(Int32(data=HAB_ACTION_EXEC))
            t_wait_plan = time.time() - t_step0 if steps > 0 else 0.0
            zr = self.follow_floor(navmesh, a, sz + self.spawn_dz)
            if zr is not None: floor_dz_max = max(floor_dz_max, abs(zr - (sz + self.spawn_dz)))
            res = self.exe.execute(a); steps += 1
            self.pub_observe.publish(Int32(data=steps))   # post-action observation request (per_step bridge mode); no-op in continuous mode
            if steps % 20 == 0:
                self.pub_label.publish(String(data=ep.get("label", ep["category"])))
            perc_wait = 0.0
            if a != STOP and self.sync:  # wait for one perception result on the post-action frame (Habitat-mode parity)
                t_after = time.time(); self.wait_until(lambda: self.last_cloud_t > t_after, self.perc_timeout); perc_wait = time.time() - t_after
            if self.frame_every and (steps % self.frame_every == 1 or a == STOP) and self.last_rgb is not None:   # post-action frame
                self.save_frame(os.path.join(self.out_dir, f"frames_{eid}"), steps)
            actions.append([a, round(res["achieved"], 3), res["collided"], round(res["duration"], 2), round(perc_wait, 2), round(t_wait_plan, 2)])
            if steps % 5 == 1 or res["collided"]:
                p = self.gt or (0, 0, 0, 0)
                self.get_logger().info(f"step {steps:3d} {res['action']:12s} achieved {res['achieved']:.3f} coll={res['collided']} exec={res['duration']:.1f}s perc={perc_wait:.1f}s plan={t_wait_plan:.1f}s pos=({p[0]:.2f},{p[1]:.2f}) yaw={math.degrees(p[3]):.0f} t={time.time()-t_start:.0f}s")
            if a == STOP:
                stopped = True; break
            t_step0 = time.time()
            self.pub_state.publish(Int32(data=HAB_ACTION_FINISH))
            if self.ros_state == ROS_FINISH:
                stopped = True; break

        # metrics
        gx, gy, gz_, gyaw = self.gt if self.gt else (sx, sy, sz, syaw)
        dist, ginfo = self.geodesic(navmesh, [gx, gy, gz_], view_pts)
        dtg = dist if dist is not None else float("inf")
        success = bool(stopped and dist is not None and dist <= self.success_distance)
        eucl_obj = min(math.hypot(gx - p[0], gy - p[1]) for p in goal_pos_ros) if goal_pos_ros else float("inf")
        L = max(self.exe.stats["path_length"], 1e-6); geo0 = float(ep["geodesic_distance"])
        spl = float(success) * geo0 / max(L, geo0)
        soft = max(0.0, 1.0 - (dtg if math.isfinite(dtg) else geo0) / max(geo0, 1e-6)) * geo0 / max(L, geo0)
        rec = dict(episode_key=eid, index=ep["index"], episode_id=ep["episode_id"], scene=ep["scene_id"], category=ep["category"], success=success, spl=spl, soft_spl=soft,
                   distance_to_goal=dtg, euclid_to_object=eucl_obj, stopped=stopped, steps=steps, path_length=L, geodesic_start=geo0,
                   collisions=self.exe.stats["collisions"], blocked_forward=self.exe.stats["blocked_forward"],
                   wall_time=time.time() - t_start, expl_state=self.expl_state, expl_result=self.expl_result,
                   final_pose_ros=[gx, gy, gz_, gyaw], actions=actions, geodesic_info=ginfo, success_distance=self.success_distance,
                   rgb_frames=self.rgb_n, rgb_distinct=self.rgb_distinct, block_mode=self.block_mode, perception_timeout=self.perc_timeout,
                   floor_dz_max=round(floor_dz_max, 3),
                   perc_timeouts=sum(1 for x in actions if x[4] >= self.perc_timeout - 0.05))
        json.dump(rec, open(out, "w"), indent=1)
        if steps >= 20 and self.rgb_distinct < 0.3 * steps:
            self.get_logger().error(f"ep {eid}: only {self.rgb_distinct} distinct RGB frames over {steps} steps ({self.rgb_n} received) -> STALE RGB suspected")
        self.get_logger().info(f"ep {eid} [{ep['category']}] success={success} spl={spl:.3f} dtg={dtg:.2f} steps={steps} L={L:.1f} coll={rec['collisions']} t={rec['wall_time']:.0f}s")
        self.pub_state.publish(Int32(data=HAB_EPISODE_FINISH))
        self.wait_until(lambda: self.ros_state in (ROS_INIT, ROS_WAIT_TRIGGER), 20.0)

    def save_frame(self, d, step):
        try:
            os.makedirs(d, exist_ok=True); m = self.last_rgb
            import numpy as np
            arr = np.frombuffer(m.data, np.uint8).reshape(m.height, m.width, -1)[:, :, :3]
            raw = b"".join(b"\x00" + arr[i].tobytes() for i in range(m.height))
            def chunk(t, dd): return struct.pack(">I", len(dd)) + t + dd + struct.pack(">I", zlib.crc32(t + dd) & 0xffffffff)
            ihdr = struct.pack(">IIBBBBB", m.width, m.height, 8, 2, 0, 0, 0)
            open(os.path.join(d, f"step_{step:03d}.png"), "wb").write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(raw, 3)) + chunk(b"IEND", b""))
        except Exception as e:
            self.get_logger().warn(f"frame save failed: {e}")

    def run(self):
        meta = json.load(open(self.episodes_file))
        eps = meta["episodes"]
        if self.only: eps = [e for e in eps if int(e["index"]) in self.only]   # filter by index within the scene file
        # navmesh path must be a HOST path (the geodesic service runs on the host). Prefer the navmesh recomputed with the
        # ObjectNav agent settings (hm3d2gz/recompute_navmesh.py), else the scene's shipped .basis.navmesh.
        host_repo = str(self.get_parameter("host_repo").value)
        rec = f"/data/gazebo/navmesh/{self.world}.navmesh"
        if os.path.exists(rec):
            navmesh = rec.replace("/data", host_repo + "/data", 1)
        else:
            info = json.load(open(f"/data/gazebo/models/{self.world}/scene_info.json"))
            navmesh = info["navmesh"]  # already a host path (written by the converter on the host)
        self.get_logger().info(f"{len(eps)} episodes (filter {self.only or 'all'}; indices 0..{len(meta['episodes'])-1}), world {self.world}, navmesh {navmesh}")
        self.wait_until(lambda: self.gt is not None, 30.0)
        for ep in eps:
            self.run_episode(ep, navmesh)


def main():
    rclpy.init(); n = Runner(); code = 0
    try:
        n.run()
    except KeyboardInterrupt:
        pass
    except InfraFailure as e:
        n.get_logger().error(f"INFRA FAILURE: {e}"); code = 3
    n.destroy_node(); rclpy.shutdown(); raise SystemExit(code)


if __name__ == "__main__":
    main()
