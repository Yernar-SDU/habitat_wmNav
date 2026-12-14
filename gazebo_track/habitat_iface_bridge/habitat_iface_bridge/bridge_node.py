#!/usr/bin/env python3
"""
habitat_iface_bridge: make Gazebo look like Habitat to ApexNav's planner and perception node.

Inputs (ros_gz bridge)                      Outputs (Habitat contract, all with the depth image's stamp)
  /habitatbot/camera/image        Image   ->  /habitat/camera_rgb      Image rgb8, frame_id "world"
  /habitatbot/camera/depth_image  Image   ->  /habitat/camera_depth    Image 32FC1 = clip(d, 0, depth_max) / depth_max  (Habitat normalize_depth)
  /habitatbot/odom                Odometry    (diff-drive odometry, used for pose_source=slam via TF map->odom, and for gt_drift)
  /model/habitatbot/pose          TFMessage   (ground-truth model pose from gz PosePublisher)
  /habitatbot/joint_states        JointState  (camera_tilt_joint -> camera pitch)
  /evaluator/episode_origin       PoseStamped (episode start pose in the Gazebo world frame; poses are published relative to it,
                                               exactly like Habitat's GPS+compass which are relative to the episode start)
                                          ->  /habitat/odom            Odometry world->base_link, yaw only
                                          ->  /habitat/sensor_pose     Odometry: base + (0,0,camera_height), ApexNav's camera orientation formula

pose_source: gt (model pose) | slam (TF map->base_link from slam_toolbox) | gt_drift (gt + random-walk yaw bias + per-metre noise)
"""
import math, time, threading, json, urllib.request
import numpy as np
import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy, HistoryPolicy, DurabilityPolicy
from sensor_msgs.msg import Image, JointState
from std_msgs.msg import Int32
from nav_msgs.msg import Odometry
from geometry_msgs.msg import PoseStamped, Pose, Point, Quaternion
from tf2_msgs.msg import TFMessage
import tf2_ros
from tf_transformations import quaternion_from_euler, euler_from_quaternion

SENSOR_QOS = QoSProfile(reliability=ReliabilityPolicy.BEST_EFFORT, history=HistoryPolicy.KEEP_LAST, depth=5)
RELIABLE_QOS = QoSProfile(reliability=ReliabilityPolicy.RELIABLE, history=HistoryPolicy.KEEP_LAST, depth=10)
LATCHED_QOS = QoSProfile(reliability=ReliabilityPolicy.RELIABLE, history=HistoryPolicy.KEEP_LAST, depth=1,
                         durability=DurabilityPolicy.TRANSIENT_LOCAL)


def yaw_of(q):
    return euler_from_quaternion([q.x, q.y, q.z, q.w])[2]


def wrap(a):
    return (a + math.pi) % (2 * math.pi) - math.pi


class Bridge(Node):
    def __init__(self):
        super().__init__("habitat_iface_bridge")
        self.declare_parameter("pose_source", "gt")
        self.declare_parameter("depth_max", 5.0)
        self.declare_parameter("camera_height", 0.88)
        self.declare_parameter("camera_offset_x", 0.0)  # m, camera ahead of the base origin (real Go2 mount); 0 = Habitat/Gazebo
        self.declare_parameter("robot_name", "habitatbot")
        self.declare_parameter("tilt_joint", "camera_tilt_joint")
        self.declare_parameter("pitch_sign", -1.0)      # habitat pitch (+ = look up) = pitch_sign * ros tilt (+ = look down)
        self.declare_parameter("drift_yaw_rate_std", 0.005)   # rad/s random walk on yaw bias (gt_drift)
        self.declare_parameter("drift_xy_per_m_std", 0.03)    # m of translation noise per metre travelled (gt_drift)
        self.declare_parameter("map_frame", "map")
        self.declare_parameter("base_frame", "base_link")
        self.declare_parameter("publish_rate", 4.0)   # Hz; Habitat publishes observations every 0.25 s
        self.declare_parameter("publish_mode", "continuous")   # continuous: every depth frame at publish_rate | per_step: exactly one observation after each evaluator handshake message (Habitat protocol: one frame per step)
        self.pending_obs = True
        self.declare_parameter("render_url", "")   # render-swap condition: URL of render_server.py; "" = publish the Gazebo camera
        self.n_render_fail = 0
        self.declare_parameter("rgb_gain", 1.0)   # exposure-matched condition: multiply RGB by this gain (clip) before the perception stack (E-B: Habitat/Gazebo mean brightness ≈ 1.65)
        p = self.get_parameter
        self.pose_source = p("pose_source").value
        self.depth_max = float(p("depth_max").value)
        self.cam_h = float(p("camera_height").value); self.cam_dx = float(p("camera_offset_x").value)
        self.robot = p("robot_name").value
        self.tilt_joint = p("tilt_joint").value
        self.pitch_sign = float(p("pitch_sign").value)
        self.map_frame = p("map_frame").value
        self.base_frame = p("base_frame").value
        self.min_period = 1.0 / max(float(p("publish_rate").value), 0.1); self.last_pub = 0.0

        self.lock = threading.Lock()
        self.gt_pose = None            # (x, y, z, yaw) world
        self.odom_pose = None          # (x, y, yaw) odom frame
        self.tilt = 0.0
        self.origin = None             # (x, y, z, yaw) world; poses published relative to it
        self.rgb = None
        self.rng = np.random.default_rng(0)
        self.drift_yaw = 0.0; self.drift_xy = np.zeros(2); self.last_odom_xy = None; self.last_drift_t = None

        self.tfbuf = tf2_ros.Buffer(); self.tfl = tf2_ros.TransformListener(self.tfbuf, self)

        self.t_depth_wall = time.time(); self.t_rgb_wall = time.time(); self.t_gt_wall = time.time(); self.n_resub = 0; self.n_pub = 0
        self.max_rgb_depth_skew = 0.5   # s of sim time; a stale rgb must never be paired with a fresh depth (happened 2026-09-15)
        self._make_image_subs()
        # Watchdog: on 2026-09-15 both large-image subscriptions (rgb + depth, ~1.2 MB each, BEST_EFFORT, CycloneDDS over the
        # host network with the default 208 kB socket buffer) silently stopped delivering after ~1 h while the small topics
        # (pose, odom, joints) kept flowing; nothing in the graph showed it. Re-creating the subscriptions recovers.
        self.create_timer(2.0, self.watchdog)
        self.create_subscription(Odometry, f"/{self.robot}/odom", self.on_odom, SENSOR_QOS)
        self.create_subscription(TFMessage, f"/model/{self.robot}/pose", self.on_gt, SENSOR_QOS)
        self.create_subscription(JointState, f"/{self.robot}/joint_states", self.on_joints, SENSOR_QOS)
        self.create_subscription(PoseStamped, "/evaluator/episode_origin", self.on_origin, LATCHED_QOS)

        self.publish_mode = str(self.get_parameter("publish_mode").value)
        if self.publish_mode == "per_step":
            rel = QoSProfile(depth=10, reliability=ReliabilityPolicy.RELIABLE, history=HistoryPolicy.KEEP_LAST)
            self.create_subscription(Int32, "/habitat/state", self.on_hab_state, rel)          # READY(0): initial observation of the episode
            self.create_subscription(Int32, "/evaluator/observe", self.on_observe, rel)       # after every executed action
        self.pub_rgb = self.create_publisher(Image, "/habitat/camera_rgb", SENSOR_QOS)
        self.pub_depth = self.create_publisher(Image, "/habitat/camera_depth", SENSOR_QOS)
        self.pub_odom = self.create_publisher(Odometry, "/habitat/odom", RELIABLE_QOS)
        self.pub_spose = self.create_publisher(Odometry, "/habitat/sensor_pose", SENSOR_QOS)
        self.pub_gt_rel = self.create_publisher(PoseStamped, "/evaluator/gt_pose_rel", RELIABLE_QOS)  # GT for the evaluator
        self.get_logger().info(f"pose_source={self.pose_source} depth_max={self.depth_max} camera_height={self.cam_h} camera_offset_x={self.cam_dx}")

    def _make_image_subs(self):
        self.sub_rgb = self.create_subscription(Image, f"/{self.robot}/camera/image", self.on_rgb, SENSOR_QOS)
        self.sub_depth = self.create_subscription(Image, f"/{self.robot}/camera/depth_image", self.on_depth, SENSOR_QOS)

    def watchdog(self):
        now = time.time(); stale_d = now - self.t_depth_wall; stale_r = now - self.t_rgb_wall
        if stale_d < 5.0 and stale_r < 5.0:
            return
        if now - self.t_gt_wall > 5.0:
            self.get_logger().error(f"no depth/rgb frame for {stale_d:.0f}/{stale_r:.0f} s and no pose update for {now - self.t_gt_wall:.0f} s: "
                                    "simulator stalled?", throttle_duration_sec=10.0)
            return
        self.n_resub += 1
        self.get_logger().error(f"stale image input (depth {stale_d:.0f} s, rgb {stale_r:.0f} s) while the pose still updates -> "
                                f"re-creating both image subscriptions (#{self.n_resub})")
        self.destroy_subscription(self.sub_rgb); self.destroy_subscription(self.sub_depth)
        self._make_image_subs(); self.t_depth_wall = self.t_rgb_wall = now

    # ------------------------------------------------------------------ inputs
    def on_origin(self, m: PoseStamped):
        with self.lock:
            self.origin = (m.pose.position.x, m.pose.position.y, m.pose.position.z, yaw_of(m.pose.orientation))
            self.drift_yaw = 0.0; self.drift_xy[:] = 0.0; self.last_odom_xy = None
        self.get_logger().info(f"episode origin set: {self.origin}")

    def on_gt(self, m: TFMessage):
        for t in m.transforms:
            if t.child_frame_id == self.robot or t.child_frame_id.endswith(self.robot):
                tr, q = t.transform.translation, t.transform.rotation
                with self.lock:
                    self.gt_pose = (tr.x, tr.y, tr.z, yaw_of(q))
                self.t_gt_wall = time.time()

    def on_odom(self, m: Odometry):
        p, q = m.pose.pose.position, m.pose.pose.orientation
        with self.lock:
            self.odom_pose = (p.x, p.y, yaw_of(q))
            if self.pose_source == "gt_drift":
                self._update_drift(p.x, p.y, m.header.stamp.sec + m.header.stamp.nanosec * 1e-9)

    def on_joints(self, m: JointState):
        if self.tilt_joint in m.name:
            with self.lock:
                self.tilt = m.position[m.name.index(self.tilt_joint)]

    def on_hab_state(self, m: Int32):
        # evaluator handshake: READY(0) at episode start -> release the episode's first observation (the planner needs one to plan)
        if m.data == 0:
            with self.lock:
                self.pending_obs = True

    def on_observe(self, m: Int32):
        # evaluator: an action has just been executed and it now waits for exactly one perception result
        with self.lock:
            self.pending_obs = True

    def on_rgb(self, m: Image):
        self.t_rgb_wall = time.time()
        with self.lock:
            self.rgb = m

    # ------------------------------------------------------------------ pose sources
    def _update_drift(self, x, y, t):
        if self.last_odom_xy is not None:
            d = math.hypot(x - self.last_odom_xy[0], y - self.last_odom_xy[1])
            self.drift_xy += self.rng.normal(0.0, float(self.get_parameter("drift_xy_per_m_std").value) * d, 2)
        if self.last_drift_t is not None:
            dt = max(t - self.last_drift_t, 0.0)
            self.drift_yaw += self.rng.normal(0.0, float(self.get_parameter("drift_yaw_rate_std").value) * math.sqrt(dt))
        self.last_odom_xy = (x, y); self.last_drift_t = t

    def current_pose_world(self, stamp):
        """Robot pose in the Gazebo world frame according to pose_source. Returns (x, y, z, yaw) or None."""
        if self.pose_source == "gt":
            return self.gt_pose
        if self.pose_source == "gt_drift":
            if self.gt_pose is None: return None
            x, y, z, yaw = self.gt_pose
            return (x + self.drift_xy[0], y + self.drift_xy[1], z, wrap(yaw + self.drift_yaw))
        if self.pose_source == "slam":
            try:
                tf = self.tfbuf.lookup_transform(self.map_frame, self.base_frame, rclpy.time.Time())
            except Exception:
                return None
            tr, q = tf.transform.translation, tf.transform.rotation
            # slam map frame starts at the robot's start pose, i.e. it is already episode-relative; keep GT z for the height
            z = self.gt_pose[2] if self.gt_pose else 0.0
            return (tr.x, tr.y, z, yaw_of(q))
        return None

    def relative(self, pose):
        """Express pose (x, y, z, yaw) in the episode-start frame (Habitat GPS+compass convention)."""
        # slam_toolbox's map frame starts at the robot's initial odom pose, and gz OdometryPublisher initialises odom at the
        # model's spawn pose in world coordinates -> the slam estimate is (approximately) in the world frame too, so the same
        # episode-relative transform applies to every pose source.
        if self.origin is None:
            return pose
        ox, oy, oz, oyaw = self.origin
        dx, dy = pose[0] - ox, pose[1] - oy
        c, s = math.cos(-oyaw), math.sin(-oyaw)
        return (c * dx - s * dy, s * dx + c * dy, pose[2] - oz, wrap(pose[3] - oyaw))

    # ------------------------------------------------------------------ main tick: on every depth frame
    def on_depth(self, m: Image):
        self.t_depth_wall = time.time()
        now = m.header.stamp.sec + m.header.stamp.nanosec * 1e-9
        if now < self.last_pub:            # sim time went backwards (world reset) -> never block the rate gate forever
            self.last_pub = now - self.min_period
        if self.publish_mode == "per_step":
            with self.lock:
                if not self.pending_obs: return
                self.pending_obs = False
        elif now - self.last_pub < self.min_period - 1e-3:
            return
        self.last_pub = now
        with self.lock:
            rgb = self.rgb; tilt = self.tilt
            pose_w = self.current_pose_world(m.header.stamp)
            gt = self.gt_pose
        if pose_w is None or rgb is None:
            self.get_logger().warn(f"depth frame but no {'pose' if pose_w is None else 'rgb'} yet ({self.pose_source}); not publishing",
                                   throttle_duration_sec=5.0)
            return
        skew = now - (rgb.header.stamp.sec + rgb.header.stamp.nanosec * 1e-9)
        if abs(skew) > self.max_rgb_depth_skew:
            self.get_logger().error(f"rgb is {skew:.2f} s older than depth -> frame dropped (stale rgb subscription?)", throttle_duration_sec=5.0)
            return
        self.n_pub += 1
        stamp = m.header.stamp
        # depth: float32 metres from gz -> normalized [0,1], inf/nan -> 1.0 (beyond range, like Habitat's clipped max)
        d = np.frombuffer(m.data, dtype=np.float32).reshape(m.height, m.width).copy()
        d[~np.isfinite(d)] = self.depth_max
        d = np.clip(d, 0.0, self.depth_max) / self.depth_max
        depth = Image(header=m.header, height=m.height, width=m.width, encoding="32FC1", is_bigendian=0, step=m.width * 4)
        depth.header.frame_id = "world"; depth.data = d.astype(np.float32).tobytes()
        rgb_data = rgb.data
        render_url = str(self.get_parameter("render_url").value)
        if render_url and gt is not None:   # render swap: Habitat's renderer at the ground-truth pose, Gazebo depth/physics unchanged
            try:
                req = urllib.request.Request(render_url + "/render", data=json.dumps({"pos_ros": [gt[0], gt[1], gt[2]], "yaw_ros": gt[3], "pitch": self.pitch_sign * tilt,
                                                                                         "width": rgb.width, "height": rgb.height}).encode(), headers={"Content-Type": "application/json"})
                with urllib.request.urlopen(req, timeout=0.6) as resp:
                    buf = resp.read()
                if len(buf) == rgb.height * rgb.width * 3: rgb_data = buf
                else: raise ValueError(f"render size {len(buf)} != {rgb.height * rgb.width * 3}")
            except Exception as e:
                self.n_render_fail += 1
                self.get_logger().warn(f"render swap failed ({self.n_render_fail}): {e}; publishing the Gazebo frame", throttle_duration_sec=5.0)
        gain = float(self.get_parameter("rgb_gain").value)
        if abs(gain - 1.0) > 1e-6:   # same operation as render_parity.py --match-brightness: global gain, clip to 8 bit
            rgb_data = np.clip(np.frombuffer(rgb.data, dtype=np.uint8).astype(np.float64) * gain, 0, 255).astype(np.uint8).tobytes()
        rgb_out = Image(header=m.header, height=rgb.height, width=rgb.width, encoding=rgb.encoding if rgb.encoding else "rgb8",
                        is_bigendian=rgb.is_bigendian, step=rgb.step, data=rgb_data)
        rgb_out.header.frame_id = "world"; rgb_out.header.stamp = stamp

        x, y, z, yaw = self.relative(pose_w)
        odom = Odometry(); odom.header.stamp = stamp; odom.header.frame_id = "world"; odom.child_frame_id = "base_link"
        q = quaternion_from_euler(0.0, 0.0, yaw)
        odom.pose.pose = Pose(position=Point(x=x, y=y, z=z), orientation=Quaternion(x=q[0], y=q[1], z=q[2], w=q[3]))
        # camera: ApexNav's habitat2ros formula, pitch in Habitat convention (+ = look up)
        pitch_h = self.pitch_sign * tilt
        qc = quaternion_from_euler(pitch_h + math.pi / 2.0, math.pi, yaw + math.pi / 2.0)
        spose = Odometry(); spose.header.stamp = stamp; spose.header.frame_id = "world"; spose.child_frame_id = "base_link"
        spose.pose.pose = Pose(position=Point(x=x + self.cam_dx * math.cos(yaw), y=y + self.cam_dx * math.sin(yaw), z=z + self.cam_h),
                               orientation=Quaternion(x=qc[0], y=qc[1], z=qc[2], w=qc[3]))

        self.pub_depth.publish(depth); self.pub_spose.publish(spose); self.pub_rgb.publish(rgb_out); self.pub_odom.publish(odom)
        if gt is not None:  # ground truth (episode-relative) for the evaluator regardless of pose_source
            gx, gy, gz, gyaw = self.relative(gt)
            gm = PoseStamped(); gm.header.stamp = stamp; gm.header.frame_id = "world"
            gq = quaternion_from_euler(0, 0, gyaw)
            gm.pose = Pose(position=Point(x=gx, y=gy, z=gz), orientation=Quaternion(x=gq[0], y=gq[1], z=gq[2], w=gq[3]))
            self.pub_gt_rel.publish(gm)


def main():
    rclpy.init()
    n = Bridge()
    try:
        rclpy.spin(n)
    except KeyboardInterrupt:
        pass
    n.destroy_node(); rclpy.shutdown()


if __name__ == "__main__":
    main()
