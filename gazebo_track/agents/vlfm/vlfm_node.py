#!/usr/bin/env python3
"""
VLFM (Yokoyama et al., ICRA 2024; bdaiinstitute/vlfm @ 584ed56) as one ROS agent process for the Habitat->Gazebo benchmark.

The policy is VLFM's own HM3D policy (ITMPolicyV2 + its HabitatMixin behaviour), without habitat-lab:
  - same settings as config/experiments/vlfm_objectnav_hm3d.yaml (VLFMConfig defaults; camera 0.88 m, 640x480, HFoV 79 deg,
    depth 0.5-5 m), the same 360 deg initial spin, depth filtering and camera model;
  - frontiers from its own depth obstacle map (compute_frontiers=True, which is also what VLFM's HM3D evaluation uses:
    BaseObjectNavPolicy defaults it to True and from_config never overrides it);
  - its released HM3D PointNav weights (discrete 4 actions) in VLFM's own habitat-free network
    (non_habitat_policy.PointNavResNetNet(discrete_actions=True)) with a categorical head, argmax as in VLFM (deterministic=True);
  - its detectors through the shared perception servers (same models: YOLOv7-E6E, GroundingDINO SwinT-OGC, MobileSAM,
    BLIP-2 ITM), sending VLFM's own thresholds explicitly because those servers take them per request.

ROS contract (identical in habitat_iface_sim and in Gazebo through habitat_iface_bridge + objectnav_evaluator):
  in : /habitat/camera_rgb, /habitat/camera_depth (32FC1 = clip(d, 0, 5) / 5), /habitat/odom (episode frame: x forward,
       y left, yaw CCW = VLFM's [gps_x, -gps_y], compass), /habitat/state, /detector/label, /move_base_simple/goal (trigger),
       /evaluator/episode_origin
  out: /habitat/plan_action (0 stop, 1 forward, 2 left, 3 right), /ros/state (ApexNav's FSM codes), /agent/observed
       (one heartbeat per processed observation; the evaluator's sync wait), /ros/expl_state (0 initialise, 1 explore,
       2 navigate), /ros/expl_result (stop reason: 1 target within the PointNav stop radius, 2 no frontier left, 3 map edge)
One action per observation: the action for step t is computed from the first complete observation after action t-1 ran.

Runs in ~/venvs/vlfm (venv on top of conda env apexnav + frontier_exploration, depth_camera_filtering) through ros2shim:
  PYTHONPATH=gazebo_track/ros2shim/shadow:gazebo_track/ros2shim:gazebo_track/third_party/vlfm ROS2SHIM_PORT=909x \
    python gazebo_track/agents/vlfm/vlfm_node.py --log-dir logs/gz/<run>/<scene>
"""
import argparse, json, math, os, sys, time

for _m in ("habitat", "habitat_baselines"):   # keep VLFM on its habitat-free code paths
    sys.modules.setdefault(_m, None)

import numpy as np
import requests
import torch

import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy, HistoryPolicy
from std_msgs.msg import Int32, String
from sensor_msgs.msg import Image
from nav_msgs.msg import Odometry
from geometry_msgs.msg import PoseStamped
from cv_bridge import CvBridge

import vlfm.policy.utils.pointnav_policy as pnp
import vlfm.vlm.server_wrapper as sw
from depth_camera_filtering import filter_depth
from vlfm.policy.base_objectnav_policy import VLFMConfig
from vlfm.policy.itm_policy import ITMPolicyV2
from vlfm.policy.utils.non_habitat_policy.nh_pointnav_policy import PointNavResNetNet
from vlfm.utils.geometry_utils import xyz_yaw_to_tf_matrix
from vlfm.vlm.detections import ObjectDetections
from vlfm.vlm.grounding_dino import GroundingDINOClient
from vlfm.vlm.yolov7 import YOLOv7Client

ROS_INIT, ROS_WAIT_TRIGGER, ROS_PLAN_ACTION, ROS_WAIT_ACTION_FINISH, ROS_PUB_ACTION, ROS_FINISH = range(6)
HAB_READY, HAB_ACTION_EXEC, HAB_ACTION_FINISH, HAB_EPISODE_FINISH = range(4)
STOP, FORWARD, LEFT, RIGHT = 0, 1, 2, 3
MODES = {"initialize": 0, "explore": 1, "navigate": 2}
REASONS = {"target": 1, "no_frontier": 2, "map_edge": 3}
DEPTH_TOPIC_MAX = 5.0            # /habitat/camera_depth = clip(d, 0, 5) / 5
MIN_DEPTH, MAX_DEPTH = 0.5, 5.0  # VLFM's HM3D depth sensor


# ---------------------------------------------------------------- perception clients (shared ApexNav servers)
def _send_request(url, **kwargs):
    """VLFM's request without its lock files: one process, one request at a time; 10 s HTTP timeout, retry for 60 s."""
    payload = {k: (sw.image_to_str(v, quality=kwargs.get("quality", 90)) if isinstance(v, np.ndarray) else v) for k, v in kwargs.items()}
    t0 = time.time()
    while True:
        try:
            r = requests.post(url, json=payload, timeout=10)
            if r.status_code == 200:
                return r.json()
            err = f"HTTP {r.status_code}"
        except requests.exceptions.RequestException as e:
            err = repr(e)
        if time.time() - t0 > 60:
            raise RuntimeError(f"{url}: {err}")
        time.sleep(0.2)


sw._send_request = _send_request


def _gdino_predict(self, image_numpy, caption=""):
    r = sw.send_request(self.url, image=image_numpy, caption=caption, box_threshold=0.35, text_threshold=0.25)   # VLFM GroundingDINO defaults
    return ObjectDetections.from_json(r, image_source=image_numpy)


def _yolo_predict(self, image_numpy):
    r = sw.send_request(self.url, image=image_numpy, agnostic_nms=False, conf_thres=0.25, iou_thres=0.45)       # VLFM YOLOv7.predict defaults
    return ObjectDetections.from_json(r, image_source=image_numpy)


GroundingDINOClient.predict = _gdino_predict
YOLOv7Client.predict = _yolo_predict


# ---------------------------------------------------------------- PointNav (discrete HM3D weights, habitat-free network)
class DiscretePointNav(torch.nn.Module):
    def __init__(self):
        super().__init__()
        self.net = PointNavResNetNet(discrete_actions=True, no_fwd_dict=True)
        self.action_distribution = torch.nn.Module()
        self.action_distribution.linear = torch.nn.Linear(512, 4)

    def act(self, observations, rnn_hidden_states, prev_actions, masks, deterministic=True):
        features, rnn_hidden_states = self.net(observations, rnn_hidden_states, prev_actions, masks)
        logits = self.action_distribution.linear(features)
        if deterministic:
            action = logits.argmax(-1, keepdim=True)
        else:
            action = torch.distributions.Categorical(logits=logits).sample().unsqueeze(-1)
        return action, rnn_hidden_states


def load_discrete_pointnav(path):
    """state_dict written by export_pointnav_sd.py; the habitat-lab key names map 1:1 except the previous-action embedding"""
    sd = torch.load(path, map_location="cpu")
    sd = {("net.prev_action_embedding_discrete.weight" if k == "net.prev_action_embedding.weight" else k): v for k, v in sd.items()}
    pol = DiscretePointNav()
    want = pol.state_dict()
    missing = [k for k in want if k not in sd]
    if missing:
        raise RuntimeError(f"PointNav weights {path}: missing {missing}")
    pol.load_state_dict({k: v for k, v in sd.items() if k in want})
    return pol.eval()


pnp.load_pointnav_policy = load_discrete_pointnav


# ---------------------------------------------------------------- the policy
class RosVLFM(ITMPolicyV2):
    """ITMPolicyV2 with the behaviour of VLFM's HabitatMixin, fed from ROS messages instead of a habitat TensorDict."""
    _stop_action = torch.tensor([[STOP]], dtype=torch.long)

    def __init__(self, pointnav_path, camera_height=0.88, camera_fov_deg=79.0, image_width=640):
        cfg = VLFMConfig()
        kw = {k: getattr(cfg, k) for k in VLFMConfig.kwaarg_names}
        kw["pointnav_policy_path"] = pointnav_path
        kw.pop("exploration_thresh")   # ITMPolicyV3 only
        super().__init__(visualize=False, compute_frontiers=True, **kw)
        self._camera_height = camera_height
        self._min_depth, self._max_depth = MIN_DEPTH, MAX_DEPTH
        self._camera_fov = math.radians(camera_fov_deg)
        self._fx = self._fy = image_width / (2 * math.tan(self._camera_fov / 2))
        self.mode = "initialize"; self.stop_reason = None

    # HabitatMixin._initialize: turn left 30 deg 12 times for a 360 deg view
    def _initialize(self):
        self.mode = "initialize"
        self._done_initializing = not self._num_steps < 11
        return torch.tensor([[LEFT]], dtype=torch.long)

    def _explore(self, observations):
        self.mode = "explore"
        a = super()._explore(observations)
        if int(a.flatten()[0]) == STOP:
            self.stop_reason = "no_frontier"
        return a

    def _pointnav(self, goal, stop=False):
        if stop:
            self.mode = "navigate"
        a = super()._pointnav(goal, stop=stop)
        if stop and self._called_stop:
            self.stop_reason = "target"
        return a

    def _cache_observations(self, o):
        """HabitatMixin._cache_observations with compute_frontiers=True; o = dict(rgb, depth (H, W) in VLFM's [0, 1], x, y, yaw)"""
        if len(self._observations_cache) > 0:
            return
        rgb = o["rgb"]; depth_raw = o["depth"]
        depth = filter_depth(depth_raw, blur_type=None)
        camera_position = np.array([o["x"], o["y"], self._camera_height])
        robot_xy = camera_position[:2]; yaw = o["yaw"]
        tf = xyz_yaw_to_tf_matrix(camera_position, yaw)
        self._obstacle_map.update_map(depth, tf, self._min_depth, self._max_depth, self._fx, self._fy, self._camera_fov)
        frontiers = self._obstacle_map.frontiers
        self._obstacle_map.update_agent_traj(robot_xy, yaw)
        self._observations_cache = {
            "frontier_sensor": frontiers,
            "nav_depth": torch.from_numpy(depth_raw).float()[None, :, :, None].to("cuda"),   # unfiltered, as in HabitatMixin
            "robot_xy": robot_xy,
            "robot_heading": yaw,
            "object_map_rgbd": [(rgb, depth, tf, self._min_depth, self._max_depth, self._fx, self._fy)],
            "value_map_rgbd": [(rgb, depth, tf, self._min_depth, self._max_depth, self._camera_fov)],
        }

    def step(self, o, first):
        """one VLFM decision; returns (action, info)"""
        self.stop_reason = None
        masks = torch.tensor([[0 if first else 1]], dtype=torch.bool, device="cuda")
        try:
            action, _ = self.act(o, None, None, masks, deterministic=True)
            a = int(action.flatten()[0])
        except StopIteration:   # VLFM: "Reached edge of map, stopping."
            a = STOP; self.stop_reason = "map_edge"; self._observations_cache = {}; self._did_reset = False
        info = dict(mode=self.mode, action=a, target_detected=bool(self._object_map.has_object(self._target_object)),
                    stop_reason=self.stop_reason, n_frontiers=int(len(self._obstacle_map.frontiers)))
        return a, info


# ---------------------------------------------------------------- ROS node
class VLFMNode(Node):
    def __init__(self, a):
        super().__init__("vlfm_agent")
        self.a = a; self.bridge = CvBridge()
        self.policy = RosVLFM(a.pointnav)
        rel = QoSProfile(reliability=ReliabilityPolicy.RELIABLE, history=HistoryPolicy.KEEP_LAST, depth=10)
        sensor = QoSProfile(reliability=ReliabilityPolicy.BEST_EFFORT, history=HistoryPolicy.KEEP_LAST, depth=10)
        self.buf = {}                 # header stamp -> {"rgb", "depth", "odom"}
        self.obs = None               # newest complete observation since the last reset of the buffer
        self.hab_state = None; self.label = None; self.triggered = False
        self.in_episode = False; self.first = True; self.can_act = False; self.pending = None; self.steps = 0
        self.ep_n = 0; self.ep_log = None; self.t_trigger = 0.0
        self.create_subscription(Image, "/habitat/camera_rgb", lambda m: self.on_part("rgb", m), sensor)
        self.create_subscription(Image, "/habitat/camera_depth", lambda m: self.on_part("depth", m), sensor)
        self.create_subscription(Odometry, "/habitat/odom", lambda m: self.on_part("odom", m), sensor)
        self.create_subscription(Int32, "/habitat/state", self.on_state, rel)
        self.create_subscription(String, "/detector/label", self.on_label, rel)
        self.create_subscription(PoseStamped, "/move_base_simple/goal", self.on_trigger, rel)
        self.create_subscription(PoseStamped, "/evaluator/episode_origin", lambda m: self.new_episode_boundary("origin"), rel)
        self.pub_action = self.create_publisher(Int32, "/habitat/plan_action", rel)
        self.pub_ros_state = self.create_publisher(Int32, "/ros/state", rel)
        self.pub_observed = self.create_publisher(Int32, "/agent/observed", rel)
        self.pub_expl_state = self.create_publisher(Int32, "/ros/expl_state", rel)
        self.pub_expl_result = self.create_publisher(Int32, "/ros/expl_result", rel)
        self.ros_state = ROS_WAIT_TRIGGER; self.t_state_pub = 0.0
        os.makedirs(a.log_dir, exist_ok=True)
        self.get_logger().info("VLFM agent ready")

    # -------------------------------------------------------------- callbacks (cheap; the policy runs in the main loop)
    def on_part(self, kind, m):
        st = m.header.stamp; key = (st.sec, st.nanosec)
        d = self.buf.setdefault(key, {}); d[kind] = m
        if len(d) == 3:
            self.obs = d
            for k in [k for k in self.buf if k <= key]:
                del self.buf[k]
        elif len(self.buf) > 20:
            self.buf.pop(min(self.buf))

    def on_state(self, m):
        self.hab_state = m.data
        if m.data == HAB_ACTION_EXEC:
            self.buf.clear(); self.obs = None          # the next complete observation is the post-action one
        elif m.data == HAB_ACTION_FINISH:
            self.can_act = True
        elif m.data == HAB_EPISODE_FINISH:
            self.end_episode("evaluator EPISODE_FINISH")

    def on_label(self, m):
        self.label = m.data

    def on_trigger(self, m):
        if not self.in_episode and self.label is not None and self.obs is not None:
            self.triggered = True

    def new_episode_boundary(self, why):
        self.buf.clear(); self.obs = None; self.label = None
        if self.in_episode:
            self.end_episode(why)

    # -------------------------------------------------------------- episode bookkeeping
    def set_state(self, s):
        self.ros_state = s; self.pub_ros_state.publish(Int32(data=s)); self.t_state_pub = time.time()

    def start_episode(self):
        self.triggered = False; self.in_episode = True; self.first = True; self.can_act = True; self.pending = None; self.steps = 0
        self.ep_n += 1; self.t_trigger = time.time()
        self.ep_log = open(os.path.join(self.a.log_dir, f"{time.strftime('%m%d_%H%M%S')}_{self.label.replace(' ', '_')}.jsonl"), "w")
        self.get_logger().info(f"episode {self.ep_n}: target '{self.label}'")
        self.set_state(ROS_PLAN_ACTION)

    def end_episode(self, why):
        if self.in_episode:
            self.get_logger().info(f"episode {self.ep_n} ended after {self.steps} actions ({why})")
        self.in_episode = False; self.pending = None; self.can_act = False; self.triggered = False
        if self.ep_log:
            self.ep_log.close(); self.ep_log = None
        self.buf.clear(); self.obs = None; self.label = None
        self.set_state(ROS_WAIT_TRIGGER)

    def observation(self, d):
        rgb = self.bridge.imgmsg_to_cv2(d["rgb"], desired_encoding="rgb8")
        dn = self.bridge.imgmsg_to_cv2(d["depth"], desired_encoding="passthrough").astype(np.float32)
        dm = np.nan_to_num(dn, nan=0.0, posinf=1.0) * DEPTH_TOPIC_MAX                                  # metres, 0 = no return
        depth = ((np.clip(dm, MIN_DEPTH, MAX_DEPTH) - MIN_DEPTH) / (MAX_DEPTH - MIN_DEPTH)).astype(np.float32)   # habitat DepthSensor normalisation
        p = d["odom"].pose.pose; q = p.orientation
        yaw = math.atan2(2.0 * (q.w * q.z + q.x * q.y), 1.0 - 2.0 * (q.y * q.y + q.z * q.z))
        return {"rgb": np.ascontiguousarray(rgb[:, :, :3]), "depth": depth, "x": float(p.position.x), "y": float(p.position.y),
                "yaw": yaw, "objectgoal": self.label}

    # -------------------------------------------------------------- main loop
    def run(self):
        while rclpy.ok():
            rclpy.spin_once(self, timeout_sec=0.01)
            if time.time() - self.t_state_pub > 0.5:
                self.set_state(self.ros_state)
            if not self.in_episode:
                if self.triggered:
                    self.start_episode()
                continue
            if self.pending is None and self.obs is not None and self.label is not None:
                d = self.obs; self.obs = None
                t0 = time.time(); o = self.observation(d)
                a, info = self.policy.step(o, self.first)
                self.first = False; self.pending = a
                self.pub_observed.publish(Int32(data=self.steps))
                self.pub_expl_state.publish(Int32(data=MODES[info["mode"]]))
                if info["stop_reason"]:
                    self.pub_expl_result.publish(Int32(data=REASONS[info["stop_reason"]]))
                info.update(step=self.steps, x=round(o["x"], 3), y=round(o["y"], 3), yaw=round(o["yaw"], 3), t_policy=round(time.time() - t0, 3))
                self.ep_log.write(json.dumps(info) + "\n"); self.ep_log.flush()
            if self.pending is not None and self.can_act:
                a = self.pending; self.pending = None; self.can_act = False; self.steps += 1
                self.pub_action.publish(Int32(data=a))
                self.set_state(ROS_WAIT_ACTION_FINISH)
                if a == STOP:
                    self.get_logger().info(f"episode {self.ep_n}: STOP after {self.steps} actions")


def main():
    ap = argparse.ArgumentParser()
    here = os.path.dirname(os.path.abspath(__file__))
    ap.add_argument("--pointnav", default=os.path.join(here, "../../third_party/vlfm/data/pointnav_weights.state_dict.pth"))
    ap.add_argument("--log-dir", default="/tmp/vlfm_agent")
    ap.add_argument("--tag", default="")   # instance name (launch.sh uses it to find/stop this process)
    a = ap.parse_args()
    rclpy.init(); n = VLFMNode(a)
    try:
        n.run()
    finally:
        n.destroy_node(); rclpy.shutdown()


if __name__ == "__main__":
    main()
