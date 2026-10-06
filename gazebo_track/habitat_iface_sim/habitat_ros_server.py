#!/usr/bin/env python3
"""Habitat side of the benchmark for ANY ROS agent: steps habitat-sim with ApexNav's ObjectNav protocol and serves exactly the
topic contract and episode handshake that the Gazebo bridge + evaluator serve, so the same agent process can be evaluated in both
worlds. Writes ep_*.json records in the evaluator's format (gazebo_track/objectnav_evaluator/run_episodes.py), so
analysis/paper_tables.gazebo_run() loads Habitat and Gazebo runs alike.

Protocol (as ApexNav's own Habitat evaluation): MOVE_FORWARD 0.25 m with allow_sliding=false, TURN 30°, LOOK 30°, STOP; success =
STOP within 0.2 m geodesic of a goal view point on the recomputed navmesh (agent radius 0.18 m, height 0.88 m, climb 0.2 m);
500 steps; RGB-D 640x480, HFoV 79°, camera at 0.88 m; depth clip(d, 0, 5) / 5. One observation per action (Habitat's cadence).
Topics: publishes /habitat/{camera_rgb,camera_depth,odom,sensor_pose}, /habitat/state, /evaluator/{observe,episode_origin},
/detector/label, /move_base_simple/goal (trigger); subscribes /habitat/plan_action, /ros/{state,expl_state,expl_result} and the
"observation processed" heartbeats /blip2/cosine_score, /detector/clouds_with_scores, /agent/observed.
Runs in conda env `apexnav` (habitat-sim 0.3.1) through ros2shim (PYTHONPATH=gazebo_track/ros2shim/shadow:gazebo_track/ros2shim,
ROS2SHIM_PORT = rosbridge port of the agent's container):
  python gazebo_track/habitat_iface_sim/habitat_ros_server.py --scene 00861-GLAQ4DNUx5U --ids 7,8,23 --out logs/gz/<run>/00861-GLAQ4DNUx5U
"""
import argparse, json, math, os, time, zlib
import numpy as np
import habitat_sim
import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy, HistoryPolicy
from std_msgs.msg import Int32, String, Float64
from sensor_msgs.msg import Image
from nav_msgs.msg import Odometry
from geometry_msgs.msg import PoseStamped, Pose, Point, Quaternion
from plan_env.msg import MultipleMasksWithConfidence
from cv_bridge import CvBridge
from tf_transformations import quaternion_from_euler

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ROS_INIT, ROS_WAIT_TRIGGER, ROS_PLAN_ACTION, ROS_WAIT_ACTION_FINISH, ROS_PUB_ACTION, ROS_FINISH = range(6)
HAB_READY, HAB_ACTION_EXEC, HAB_ACTION_FINISH, HAB_EPISODE_FINISH = range(4)
STOP, MOVE_FORWARD, TURN_LEFT, TURN_RIGHT, LOOK_DOWN, LOOK_UP = range(6)
NAMES = ["stop", "move_forward", "turn_left", "turn_right", "look_down", "look_up"]
SIM_ACTION = {MOVE_FORWARD: "move_forward", TURN_LEFT: "turn_left", TURN_RIGHT: "turn_right", LOOK_DOWN: "look_down", LOOK_UP: "look_up"}
SENSOR_QOS = QoSProfile(reliability=ReliabilityPolicy.BEST_EFFORT, history=HistoryPolicy.KEEP_LAST, depth=10)


def wrap(a):
    return (a + math.pi) % (2 * math.pi) - math.pi


def hab2ros(p):
    return np.array([-p[2], -p[0], p[1]], dtype=np.float64)


def ros2hab(p):
    return np.array([-p[1], p[2], -p[0]], dtype=np.float32)


def yaw_of_state(rot):
    """agent rotation (rotation about +Y_hab) -> yaw in the ROS frame (rotation about +Z_ros, same angle; see render_server.py)"""
    return 2.0 * math.atan2(rot.y, rot.w)


def make_sim(scene_id, navmesh, width=640, height=480, hfov=79.0, cam_h=0.88):
    key = scene_id.split("-", 1)[1]
    cfg = habitat_sim.SimulatorConfiguration()
    cfg.scene_id = f"{ROOT}/data/hm3d_v0.2/val/{scene_id}/{key}.basis.glb"
    cfg.scene_dataset_config_file = f"{ROOT}/data/hm3d_v0.2/hm3d_annotated_basis.scene_dataset_config.json"
    cfg.enable_physics = False; cfg.allow_sliding = False
    sensors = []
    for uuid, st in (("rgb", habitat_sim.SensorType.COLOR), ("depth", habitat_sim.SensorType.DEPTH)):
        s = habitat_sim.CameraSensorSpec(); s.uuid = uuid; s.sensor_type = st; s.resolution = [height, width]
        s.position = [0.0, cam_h, 0.0]; s.hfov = hfov; sensors.append(s)
    ag = habitat_sim.agent.AgentConfiguration(); ag.sensor_specifications = sensors; ag.radius = 0.18; ag.height = cam_h
    A, S = habitat_sim.agent.ActionSpec, habitat_sim.agent.ActuationSpec
    ag.action_space = {"move_forward": A("move_forward", S(amount=0.25)), "turn_left": A("turn_left", S(amount=30.0)),
                       "turn_right": A("turn_right", S(amount=30.0)), "look_up": A("look_up", S(amount=30.0)),
                       "look_down": A("look_down", S(amount=30.0))}
    sim = habitat_sim.Simulator(habitat_sim.Configuration(cfg, [ag]))
    assert sim.pathfinder.load_nav_mesh(navmesh), navmesh   # the recomputed navmesh: same as the Gazebo metric
    return sim


class Server(Node):
    def __init__(self, a):
        super().__init__("habitat_iface_sim")
        self.a = a; self.bridge = CvBridge()
        self.plan_action = None; self.ros_state = None; self.expl_state = 0; self.expl_result = 0; self.last_obs_t = 0.0
        rel = QoSProfile(reliability=ReliabilityPolicy.RELIABLE, history=HistoryPolicy.KEEP_LAST, depth=10)
        self.create_subscription(Int32, "/habitat/plan_action", lambda m: setattr(self, "plan_action", m.data), rel)
        self.create_subscription(Int32, "/ros/state", lambda m: setattr(self, "ros_state", m.data), rel)
        self.create_subscription(Int32, "/ros/expl_state", lambda m: setattr(self, "expl_state", m.data), rel)
        self.create_subscription(Int32, "/ros/expl_result", lambda m: setattr(self, "expl_result", m.data), rel)
        hb = lambda m: setattr(self, "last_obs_t", time.time())   # "the agent processed an observation"
        self.last_cos_t = 0.0; self.last_cld_t = 0.0   # per-topic arrival (diagnostics; --sync-all waits for both, as habitat_evaluation.py does)
        self.create_subscription(Float64, "/blip2/cosine_score", lambda m: (hb(m), setattr(self, "last_cos_t", time.time())), rel)
        self.create_subscription(MultipleMasksWithConfidence, "/detector/clouds_with_scores", lambda m: (hb(m), setattr(self, "last_cld_t", time.time())), rel)
        self.create_subscription(Int32, "/agent/observed", hb, rel)
        self.pub_rgb = self.create_publisher(Image, "/habitat/camera_rgb", SENSOR_QOS)
        self.pub_depth = self.create_publisher(Image, "/habitat/camera_depth", SENSOR_QOS)
        self.pub_odom = self.create_publisher(Odometry, "/habitat/odom", 10)
        self.pub_spose = self.create_publisher(Odometry, "/habitat/sensor_pose", SENSOR_QOS)
        self.pub_state = self.create_publisher(Int32, "/habitat/state", rel)
        self.pub_observe = self.create_publisher(Int32, "/evaluator/observe", rel)
        self.pub_trigger = self.create_publisher(PoseStamped, "/move_base_simple/goal", rel)
        self.pub_label = self.create_publisher(String, "/detector/label", rel)
        self.pub_origin = self.create_publisher(PoseStamped, "/evaluator/episode_origin", rel)
        self.sim = make_sim(a.scene, f"{ROOT}/data/gazebo/navmesh/{a.scene}.navmesh"); self.agent = self.sim.get_agent(0)
        self.pitch = 0.0; self.origin = None; self.rgb_last_h = None; self.rgb_distinct = 0

    # ------------------------------------------------------------------ helpers
    def spin(self, dt=0.02):
        rclpy.spin_once(self, timeout_sec=dt)

    def wait_until(self, pred, timeout, dt=0.02):
        end = time.time() + timeout
        while time.time() < end:
            if pred(): return True
            self.spin(dt)
        return pred()

    def pose_ros(self):
        st = self.agent.get_state(); p = hab2ros(st.position); return p, yaw_of_state(st.rotation)

    def publish_observation(self):
        """one observation: RGB, normalised depth, episode-relative odom and the camera pose (ApexNav's habitat2ros formulas)"""
        obs = self.sim.get_sensor_observations(); stamp = self.get_clock().now().to_msg()
        rgb = np.ascontiguousarray(obs["rgb"][:, :, :3]); depth = (np.clip(obs["depth"], 0.0, 5.0) / 5.0).astype(np.float32)
        h = zlib.crc32(rgb.tobytes()[::1013])
        if h != self.rgb_last_h: self.rgb_distinct += 1; self.rgb_last_h = h
        p, yaw = self.pose_ros(); ox, oy, oz, oyaw = self.origin
        dx, dy = p[0] - ox, p[1] - oy; c, s = math.cos(-oyaw), math.sin(-oyaw)
        x, y, z, ryaw = c * dx - s * dy, s * dx + c * dy, p[2] - oz, wrap(yaw - oyaw)
        dmsg = self.bridge.cv2_to_imgmsg(depth, encoding="passthrough"); dmsg.header.stamp = stamp; dmsg.header.frame_id = "world"
        rmsg = self.bridge.cv2_to_imgmsg(rgb, encoding="rgb8"); rmsg.header.stamp = stamp; rmsg.header.frame_id = "world"
        q = quaternion_from_euler(0.0, 0.0, ryaw)
        odom = Odometry(); odom.header.stamp = stamp; odom.header.frame_id = "world"; odom.child_frame_id = "base_link"
        odom.pose.pose = Pose(position=Point(x=float(x), y=float(y), z=float(z)), orientation=Quaternion(x=float(q[0]), y=float(q[1]), z=float(q[2]), w=float(q[3])))
        qc = quaternion_from_euler(self.pitch + math.pi / 2.0, math.pi, ryaw + math.pi / 2.0)
        sp = Odometry(); sp.header.stamp = stamp; sp.header.frame_id = "world"; sp.child_frame_id = "base_link"
        sp.pose.pose = Pose(position=Point(x=float(x), y=float(y), z=float(z + 0.88)), orientation=Quaternion(x=float(qc[0]), y=float(qc[1]), z=float(qc[2]), w=float(qc[3])))
        self.pub_depth.publish(dmsg); self.pub_spose.publish(sp); self.pub_rgb.publish(rmsg); self.pub_odom.publish(odom)

    def geodesic(self, p_ros, view_pts_hab, snap=0.2):
        pf = self.sim.pathfinder; a = ros2hab(p_ros)
        if not pf.is_navigable(a):
            s = pf.snap_point(a)
            if not (np.all(np.isfinite(s)) and np.linalg.norm(s - a) <= snap): return None
            a = np.asarray(s, dtype=np.float32)
        best = math.inf
        for t in view_pts_hab:
            path = habitat_sim.ShortestPath(); path.requested_start = a; path.requested_end = np.asarray(t, dtype=np.float32)
            if pf.find_path(path) and path.geodesic_distance < best: best = float(path.geodesic_distance)
        return best if math.isfinite(best) else None

    # ------------------------------------------------------------------ episode
    def run_episode(self, ep):
        eid = f"{ep['index']:03d}_id{ep['episode_id']}_{ep['category']}"; out = os.path.join(self.a.out, f"ep_{eid}.json")
        if os.path.exists(out):
            self.get_logger().info(f"episode {eid} done already, skipping"); return
        st = habitat_sim.AgentState(); st.position = np.asarray(ep["start_position_hab"], dtype=np.float32)
        yaw0 = ep["start_yaw_ros"]; st.rotation = np.quaternion(math.cos(yaw0 / 2), 0.0, math.sin(yaw0 / 2), 0.0)
        self.agent.set_state(st, reset_sensors=True); self.pitch = 0.0
        p0, y0 = self.pose_ros(); self.origin = (p0[0], p0[1], p0[2], y0); self.rgb_distinct = 0; self.rgb_last_h = None
        o = PoseStamped(); o.header.frame_id = "world"; q = quaternion_from_euler(0, 0, y0)
        o.pose = Pose(position=Point(x=float(p0[0]), y=float(p0[1]), z=float(p0[2])), orientation=Quaternion(x=float(q[0]), y=float(q[1]), z=float(q[2]), w=float(q[3])))
        self.pub_origin.publish(o); label = ep.get("label", ep["category"]); self.pub_label.publish(String(data=label))
        self.plan_action = None; self.expl_state = 0; self.expl_result = 0
        self.wait_until(lambda: self.ros_state is not None, 10.0)
        if self.ros_state not in (ROS_INIT, ROS_WAIT_TRIGGER):
            self.pub_state.publish(Int32(data=HAB_EPISODE_FINISH)); self.wait_until(lambda: self.ros_state in (ROS_INIT, ROS_WAIT_TRIGGER), 20.0)
        time.sleep(1.0); self.spin(0.3)
        t_start = time.time(); steps = 0; stopped = False; actions = []; path_len = 0.0; collisions = 0; blocked = 0; sync_state = []
        self.pub_state.publish(Int32(data=HAB_READY)); self.publish_observation()
        t_trig = time.time()
        while self.plan_action is None and time.time() - t_trig < 120.0:
            self.pub_label.publish(String(data=label))
            if self.ros_state in (ROS_INIT, ROS_WAIT_TRIGGER):
                self.pub_trigger.publish(PoseStamped()); self.publish_observation()
            self.wait_until(lambda: self.plan_action is not None, 1.0)
        if self.plan_action is None:
            raise RuntimeError(f"episode {eid}: agent never acted (state {self.ros_state})")
        t_step0 = time.time()
        while steps < self.a.max_steps and time.time() - t_start < self.a.wall_timeout:
            if not self.wait_until(lambda: self.plan_action is not None, 60.0):
                self.get_logger().warn("no plan_action within 60 s; giving up on this episode"); break
            a = self.plan_action; self.plan_action = None; self.pub_state.publish(Int32(data=HAB_ACTION_EXEC))
            t_wait_plan = time.time() - t_step0 if steps > 0 else 0.0; t0 = time.time(); achieved = 0.0; coll = False
            if a in SIM_ACTION:
                before, yb = self.pose_ros()
                so = self.sim.step(SIM_ACTION[a]); coll = bool(so.get("collided", False))
                after, ya = self.pose_ros()
                if a == MOVE_FORWARD:
                    achieved = float(np.linalg.norm((after - before)[:2])); path_len += achieved
                    if coll: collisions += 1
                    if achieved < 0.05: blocked += 1
                elif a in (TURN_LEFT, TURN_RIGHT):
                    achieved = wrap(ya - yb)
                else:
                    self.pitch = max(-math.pi / 2, min(math.pi / 2, self.pitch + (math.radians(30) if a == LOOK_UP else -math.radians(30))))
                    achieved = self.pitch
            steps += 1; exec_t = time.time() - t0
            self.pub_observe.publish(Int32(data=steps)); perc_wait = 0.0
            if a != STOP:
                t_after = time.time(); self.publish_observation()
                if self.a.sync_all:   # ApexNav's Habitat evaluation publishes the ITM score AND the detections before the planner acts
                    self.wait_until(lambda: self.last_cos_t > t_after and self.last_cld_t > t_after, self.a.perception_timeout)
                elif self.a.sync: self.wait_until(lambda: self.last_obs_t > t_after, self.a.perception_timeout)
                sync_state.append([int(self.last_cos_t > t_after), int(self.last_cld_t > t_after)])   # which results were in when the planner was released
                perc_wait = time.time() - t_after
            actions.append([a, round(achieved, 3), coll, round(exec_t, 2), round(perc_wait, 2), round(t_wait_plan, 2)])
            if steps % 20 == 0: self.pub_label.publish(String(data=label))
            if a == STOP: stopped = True; break
            t_step0 = time.time(); self.pub_state.publish(Int32(data=HAB_ACTION_FINISH))
            if self.ros_state == ROS_FINISH: stopped = True; break
        p, yaw = self.pose_ros()
        view_pts = [vp for g in ep["goals"] for vp in g["view_points_hab"]]
        dist = self.geodesic(p, view_pts); dtg = dist if dist is not None else float("inf")
        success = bool(stopped and dist is not None and dist <= self.a.success)
        geo0 = float(ep["geodesic_distance"]); L = max(path_len, 1e-6)
        spl = float(success) * geo0 / max(L, geo0); soft = max(0.0, 1.0 - (dtg if math.isfinite(dtg) else geo0) / max(geo0, 1e-6)) * geo0 / max(L, geo0)
        goal_pos_ros = [g["position_ros"] for g in ep["goals"]]
        rec = dict(episode_key=eid, index=ep["index"], episode_id=ep["episode_id"], scene=ep["scene_id"], category=ep["category"], success=success,
                   spl=spl, soft_spl=soft, distance_to_goal=dtg, euclid_to_object=min(math.hypot(p[0] - g[0], p[1] - g[1]) for g in goal_pos_ros),
                   stopped=stopped, steps=steps, path_length=L, geodesic_start=geo0, collisions=collisions, blocked_forward=blocked,
                   wall_time=time.time() - t_start, expl_state=self.expl_state, expl_result=self.expl_result, final_pose_ros=[*map(float, p), yaw],
                   actions=actions, success_distance=self.a.success, rgb_frames=steps + 1, rgb_distinct=self.rgb_distinct, block_mode="habitat",
                   perception_timeout=self.a.perception_timeout, simulator="habitat", kinematics="habitat", agent=self.a.agent,
                   perc_timeouts=sum(1 for x in actions if x[4] >= self.a.perception_timeout - 0.05),
                   sync_all=bool(self.a.sync_all), sync_state=sync_state)
        os.makedirs(self.a.out, exist_ok=True); json.dump(rec, open(out, "w"), indent=1)
        self.get_logger().info(f"ep {eid} [{ep['category']}] success={success} spl={spl:.3f} dtg={dtg:.2f} steps={steps} t={rec['wall_time']:.0f}s")
        self.pub_state.publish(Int32(data=HAB_EPISODE_FINISH)); self.wait_until(lambda: self.ros_state in (ROS_INIT, ROS_WAIT_TRIGGER), 20.0)

    def run(self):
        key = self.a.scene.split("-", 1)[1]
        eps = json.load(open(f"{ROOT}/data/gazebo/episodes/{key}.json"))["episodes"]
        ids = [int(x) for x in self.a.ids.split(",") if x.strip()]
        for ep in (e for e in eps if not ids or int(e["index"]) in ids):
            self.run_episode(ep)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scene", required=True); ap.add_argument("--ids", default=""); ap.add_argument("--out", required=True)
    ap.add_argument("--max-steps", type=int, default=500); ap.add_argument("--success", type=float, default=0.2)
    ap.add_argument("--sync", type=int, default=1); ap.add_argument("--perception-timeout", type=float, default=15.0)
    ap.add_argument("--wall-timeout", type=float, default=1500.0); ap.add_argument("--agent", default="apexnav")   # stored in each record
    ap.add_argument("--sync-all", type=int, default=int(os.environ.get("HAB_SYNC_ALL", "0")))   # 1: wait for the ITM score and the detections
    a = ap.parse_args(); rclpy.init(); n = Server(a)
    try:
        n.run()
    finally:
        n.destroy_node(); rclpy.shutdown()


if __name__ == "__main__":
    main()
