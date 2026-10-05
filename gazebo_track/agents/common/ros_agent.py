"""The benchmark's agent side of the ROS contract (gazebo_track/agents/README.md), shared by agents that run one policy decision per
observation. A policy object provides `step(obs, first) -> (action, info)` with
  obs  = dict(rgb (H, W, 3) uint8, depth_m (H, W) float32 metres with 0 = no return, x, y, yaw (episode frame: x forward, y left,
              yaw CCW; Habitat GPS = (x, -y), compass = yaw), objectgoal (label: chair, bed, potted plant, toilet, tv, couch))
  info = dict(mode_code: int, reason_code: int or None, ...)   -> /ros/expl_state, /ros/expl_result, per-episode JSONL log
Runs through ros2shim (rclpy over rosbridge). Same handshake as agents/vlfm/vlfm_node.py."""
import json, math, os, time
import numpy as np
import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy, HistoryPolicy
from std_msgs.msg import Int32, String
from sensor_msgs.msg import Image
from nav_msgs.msg import Odometry
from geometry_msgs.msg import PoseStamped
from cv_bridge import CvBridge

ROS_INIT, ROS_WAIT_TRIGGER, ROS_PLAN_ACTION, ROS_WAIT_ACTION_FINISH, ROS_PUB_ACTION, ROS_FINISH = range(6)
HAB_READY, HAB_ACTION_EXEC, HAB_ACTION_FINISH, HAB_EPISODE_FINISH = range(4)
STOP = 0
DEPTH_TOPIC_MAX = 5.0   # /habitat/camera_depth = clip(d, 0, 5) / 5


class RosAgentNode(Node):
    def __init__(self, name, policy, log_dir):
        super().__init__(name)
        self.policy = policy; self.log_dir = log_dir; self.bridge = CvBridge()
        rel = QoSProfile(reliability=ReliabilityPolicy.RELIABLE, history=HistoryPolicy.KEEP_LAST, depth=10)
        sensor = QoSProfile(reliability=ReliabilityPolicy.BEST_EFFORT, history=HistoryPolicy.KEEP_LAST, depth=10)
        self.buf = {}; self.obs = None
        self.label = None; self.triggered = False
        self.in_episode = False; self.first = True; self.can_act = False; self.pending = None; self.steps = 0
        self.ep_n = 0; self.ep_log = None
        self.create_subscription(Image, "/habitat/camera_rgb", lambda m: self.on_part("rgb", m), sensor)
        self.create_subscription(Image, "/habitat/camera_depth", lambda m: self.on_part("depth", m), sensor)
        self.create_subscription(Odometry, "/habitat/odom", lambda m: self.on_part("odom", m), sensor)
        self.create_subscription(Int32, "/habitat/state", self.on_state, rel)
        self.create_subscription(String, "/detector/label", lambda m: setattr(self, "label", m.data), rel)
        self.create_subscription(PoseStamped, "/move_base_simple/goal", self.on_trigger, rel)
        self.create_subscription(PoseStamped, "/evaluator/episode_origin", lambda m: self.boundary("origin"), rel)
        self.pub_action = self.create_publisher(Int32, "/habitat/plan_action", rel)
        self.pub_ros_state = self.create_publisher(Int32, "/ros/state", rel)
        self.pub_observed = self.create_publisher(Int32, "/agent/observed", rel)
        self.pub_expl_state = self.create_publisher(Int32, "/ros/expl_state", rel)
        self.pub_expl_result = self.create_publisher(Int32, "/ros/expl_result", rel)
        self.ros_state = ROS_WAIT_TRIGGER; self.t_state_pub = 0.0
        os.makedirs(log_dir, exist_ok=True)
        self.get_logger().info(f"{name} ready")

    # ---------------------------------------------------------------- callbacks (cheap; the policy runs in the main loop)
    def on_part(self, kind, m):
        st = m.header.stamp; key = (st.sec, st.nanosec)
        d = self.buf.setdefault(key, {}); d[kind] = m
        if len(d) == 3:   # rgb, depth and odom of one observation share a stamp in both worlds
            self.obs = d
            for k in [k for k in self.buf if k <= key]:
                del self.buf[k]
        elif len(self.buf) > 20:
            self.buf.pop(min(self.buf))

    def on_state(self, m):
        if m.data == HAB_ACTION_EXEC:
            self.buf.clear(); self.obs = None          # the next complete observation is the post-action one
        elif m.data == HAB_ACTION_FINISH:
            self.can_act = True
        elif m.data == HAB_EPISODE_FINISH:
            self.end_episode("evaluator EPISODE_FINISH")

    def on_trigger(self, m):
        if not self.in_episode and self.label is not None and self.obs is not None:
            self.triggered = True

    def boundary(self, why):
        self.buf.clear(); self.obs = None; self.label = None
        if self.in_episode:
            self.end_episode(why)

    # ---------------------------------------------------------------- episodes
    def set_state(self, s):
        self.ros_state = s; self.pub_ros_state.publish(Int32(data=s)); self.t_state_pub = time.time()

    def start_episode(self):
        self.triggered = False; self.in_episode = True; self.first = True; self.can_act = True; self.pending = None; self.steps = 0
        self.ep_n += 1
        self.ep_log = open(os.path.join(self.log_dir, f"{time.strftime('%m%d_%H%M%S')}_{self.label.replace(' ', '_')}.jsonl"), "w")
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
        p = d["odom"].pose.pose; q = p.orientation
        yaw = math.atan2(2.0 * (q.w * q.z + q.x * q.y), 1.0 - 2.0 * (q.y * q.y + q.z * q.z))
        return dict(rgb=np.ascontiguousarray(rgb[:, :, :3]), depth_m=np.nan_to_num(dn, nan=0.0, posinf=1.0) * DEPTH_TOPIC_MAX,
                    x=float(p.position.x), y=float(p.position.y), yaw=yaw, objectgoal=self.label)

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
                self.first = False; self.pending = int(a)
                self.pub_observed.publish(Int32(data=self.steps))
                if info.get("mode_code") is not None:
                    self.pub_expl_state.publish(Int32(data=int(info["mode_code"])))
                if info.get("reason_code") is not None:
                    self.pub_expl_result.publish(Int32(data=int(info["reason_code"])))
                info.update(step=self.steps, x=round(o["x"], 3), y=round(o["y"], 3), yaw=round(o["yaw"], 3), t_policy=round(time.time() - t0, 3))
                self.ep_log.write(json.dumps(info, default=str) + "\n"); self.ep_log.flush()
            if self.pending is not None and self.can_act:
                a = self.pending; self.pending = None; self.can_act = False; self.steps += 1
                self.pub_action.publish(Int32(data=a))
                self.set_state(ROS_WAIT_ACTION_FINISH)
                if a == STOP:
                    self.get_logger().info(f"episode {self.ep_n}: STOP after {self.steps} actions")


def spin(name, policy, log_dir):
    rclpy.init(); n = RosAgentNode(name, policy, log_dir)
    try:
        n.run()
    finally:
        n.destroy_node(); rclpy.shutdown()
