#!/usr/bin/env python3
"""Go2 EDU driver for the real-robot check: /cmd_vel Twist -> Unitree sport-mode Move(vx, vy, vyaw) at 25 Hz.

  python3 go2_driver.py --ros-args -p backend:=ros     # real robot (needs the unitree_api messages of unitree_ros2)
  python3 go2_driver.py --ros-args -p backend:=fake    # dry run without a robot

Commands (backend ros): unitree_api/msg/Request on /api/sport/request, api ids as in unitree_sdk2py/go2/sport/sport_api.py
(StopMove 1003, Move 1008 with parameter {"x": vx, "y": vy, "z": vyaw}). Unitree's own obstacle avoidance is switched off once
at start (/api/obstacles_avoid/request, SwitchSet 1001, {"enable": false}) so that blocked moves follow the study's executor
contract, not the firmware. The robot must already stand in sport mode (operator, with the remote).
Pose: /utlidar/robot_odom (nav_msgs/Odometry from the robot) republished as /go2/odom and as the TFMessage /model/go2/pose
that habitat_iface_bridge reads (robot_name:=go2, pose_source:=gt). The fake backend integrates the commands and simulates
a square room (fake_room m wide) that drives /go2/obstacle_ahead, so blocking and the step back can be tested without hardware.
Safety (decide()): nothing is sent unless /operator/arm is true (the runner arms it for a run only); forward motion refused while
/go2/obstacle_ahead is true or stale; all motion stopped (StopMove) on /go2/emergency, stale odometry or a zero command; one
StopMove when the command stream ends and at shutdown. Speed caps. The operator's Unitree remote stays the emergency stop.
"""
import json
import math
import time

SPORT_STOPMOVE, SPORT_MOVE = 1003, 1008
OA_SWITCH_SET = 1001


def shape_command(vx, vy, wz, obstacle, v_max=0.35, vy_max=0.25, w_max=0.8):
    """Clamp a body-frame command and refuse forward motion towards an obstacle. Backward and sideways motion stay allowed:
    the executor's step back to the pre-action pose moves away from the obstacle."""
    c = lambda v, m: max(-m, min(m, float(v)))
    vx, vy, wz = c(vx, v_max), c(vy, vy_max), c(wz, w_max)
    if obstacle and vx > 0.0:
        vx = 0.0
    return vx, vy, wz


def decide(cmd, age_cmd, armed, obstacle, emergency, odom_ok, cmd_timeout=0.2, **caps):
    """One control tick -> (kind, (vx, vy, wz)). kind: "idle" = send nothing (unarmed, or no command for longer than cmd_timeout:
    the remote keeps control), "stop" = StopMove (emergency, no fresh odometry, or a zero command: the robot stands still for the
    next frame), "move" = Move with the shaped command."""
    zero = (0.0, 0.0, 0.0)
    if not armed or age_cmd > cmd_timeout:
        return "idle", zero
    if emergency or not odom_ok:
        return "stop", zero
    v = shape_command(*cmd, obstacle=obstacle, **caps)
    if max(abs(x) for x in v) < 1e-3:
        return "stop", zero
    return "move", v


def room_clearance(x, y, yaw, half=3.0, front_x=0.35, half_width=0.21):
    """Fake backend: free distance ahead of the body front inside the square room |x|, |y| <= half (m)."""
    c, s = math.cos(yaw), math.sin(yaw); best = math.inf
    for off in (-half_width, 0.0, half_width):           # three rays across the body width
        px, py = x - s * off, y + c * off
        for t in ((half - px) / c if c > 1e-9 else math.inf, (-half - px) / c if c < -1e-9 else math.inf,
                  (half - py) / s if s > 1e-9 else math.inf, (-half - py) / s if s < -1e-9 else math.inf):
            if t >= 0.0:
                best = min(best, t)
    return best - front_x


def main():
    import rclpy
    from rclpy.node import Node
    from rclpy.qos import qos_profile_sensor_data
    from geometry_msgs.msg import Twist, TransformStamped, Quaternion
    from rclpy.qos import QoSProfile, ReliabilityPolicy, HistoryPolicy, DurabilityPolicy
    LATCHED = QoSProfile(reliability=ReliabilityPolicy.RELIABLE, history=HistoryPolicy.KEEP_LAST, depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)
    from nav_msgs.msg import Odometry
    from std_msgs.msg import Bool, String
    from tf2_msgs.msg import TFMessage

    class Go2Driver(Node):
        def __init__(self):
            super().__init__("go2_driver")
            for k, v in dict(backend="ros", rate_hz=25.0, v_max=0.35, vy_max=0.25, w_max=0.8, cmd_timeout=0.2, obstacle_stale=0.3,
                             stop_distance=0.30, odom_topic="/utlidar/robot_odom", robot_name="go2", disable_avoidance=True,
                             fake_room=6.0, odom_stale=0.2).items():
                self.declare_parameter(k, v)
            g = lambda k: self.get_parameter(k).value
            self.backend = str(g("backend")); self.robot = str(g("robot_name")); self.dt = 1.0 / float(g("rate_hz"))
            self.caps = dict(v_max=float(g("v_max")), vy_max=float(g("vy_max")), w_max=float(g("w_max")))
            self.cmd_timeout = float(g("cmd_timeout")); self.obst_stale = float(g("obstacle_stale")); self.stop_d = float(g("stop_distance"))
            self.cmd = (0.0, 0.0, 0.0); self.t_cmd = -1e9; self.obst = True; self.t_obst = -1e9; self.emerg = True; self.t_emerg = -1e9
            self.armed = False; self.state = "idle"; self.t_stop = 0.0; self.n_emerg = 0; self.t_odom = -1e9; self.odom_stale = float(g("odom_stale"))
            self.create_subscription(Bool, "/operator/arm", self.on_arm, LATCHED)
            self.create_subscription(Twist, "/cmd_vel", self.on_cmd, 10)
            self.pub_odom = self.create_publisher(Odometry, "/go2/odom", 10)
            self.pub_tf = self.create_publisher(TFMessage, f"/model/{self.robot}/pose", 10)
            self.pub_status = self.create_publisher(String, "/go2/driver_status", 10)
            if self.backend == "ros":
                from unitree_api.msg import Request   # unitree_ros2/cyclonedds_ws/src/unitree/unitree_api, built in the workspace
                self.Request = Request
                self.pub_sport = self.create_publisher(Request, "/api/sport/request", 10)
                self.pub_oa = self.create_publisher(Request, "/api/obstacles_avoid/request", 10)
                self.create_subscription(Bool, "/go2/obstacle_ahead", self.on_obst, 10)
                self.create_subscription(Bool, "/go2/emergency", self.on_emerg, 10)
                self.create_subscription(Odometry, str(g("odom_topic")), self.on_robot_odom, qos_profile_sensor_data)
                self.avoid_off = bool(g("disable_avoidance")); self.n_oa = 0
            elif self.backend == "fake":
                self.pose = [0.0, 0.0, 0.0]; self.half = float(g("fake_room")) / 2.0
                self.pub_obst = self.create_publisher(Bool, "/go2/obstacle_ahead", 10)
                self.pub_em = self.create_publisher(Bool, "/go2/emergency", 10)
            else:
                raise SystemExit(f"unknown backend {self.backend}")
            self.create_timer(self.dt, self.tick)
            self.get_logger().info(f"backend={self.backend} caps={self.caps} cmd_timeout={self.cmd_timeout}")

        # ------------------------------------------------------------ inputs
        def on_cmd(self, m):
            self.cmd = (m.linear.x, m.linear.y, m.angular.z); self.t_cmd = time.monotonic()

        def on_obst(self, m):
            self.obst = bool(m.data); self.t_obst = time.monotonic()

        def on_emerg(self, m):
            self.emerg = bool(m.data); self.t_emerg = time.monotonic()

        def on_arm(self, m):
            self.armed = bool(m.data); self.get_logger().info(f"armed={self.armed}")

        def on_robot_odom(self, m):
            p, q = m.pose.pose.position, m.pose.pose.orientation; self.t_odom = time.monotonic()
            self.publish_pose(p.x, p.y, p.z, q, m.twist.twist)

        # ------------------------------------------------------------ outputs
        def publish_pose(self, x, y, z, q, twist=None):
            o = Odometry(); o.header.stamp = self.get_clock().now().to_msg(); o.header.frame_id = "odom"; o.child_frame_id = self.robot
            o.pose.pose.position.x, o.pose.pose.position.y, o.pose.pose.position.z = float(x), float(y), float(z)
            o.pose.pose.orientation = q
            if twist is not None:
                o.twist.twist = twist
            self.pub_odom.publish(o)
            t = TransformStamped(); t.header = o.header; t.child_frame_id = self.robot
            t.transform.translation.x, t.transform.translation.y, t.transform.translation.z = float(x), float(y), float(z)
            t.transform.rotation = q
            self.pub_tf.publish(TFMessage(transforms=[t]))

        def send(self, pub, api_id, param):
            r = self.Request(); r.header.identity.id = time.monotonic_ns() & ((1 << 62) - 1); r.header.identity.api_id = api_id
            r.parameter = json.dumps(param); pub.publish(r)

        def stop(self):
            if self.backend == "ros":
                self.send(self.pub_sport, SPORT_STOPMOVE, {})

        # ------------------------------------------------------------ loop
        def tick(self):
            now = time.monotonic()
            if self.backend == "ros" and self.avoid_off and self.n_oa < 5:   # repeated a few times while discovery settles
                self.send(self.pub_oa, OA_SWITCH_SET, {"enable": False}); self.n_oa += 1
            if self.backend == "fake":
                x, y, yaw = self.pose
                obstacle = room_clearance(x, y, yaw, self.half) < self.stop_d; emergency = False; odom_ok = True
                self.pub_obst.publish(Bool(data=obstacle)); self.pub_em.publish(Bool(data=False))
            else:
                obstacle = self.obst or (now - self.t_obst > self.obst_stale)
                emergency = self.emerg or (now - self.t_emerg > self.obst_stale)
                odom_ok = now - self.t_odom < self.odom_stale
            kind, (vx, vy, wz) = decide(self.cmd, now - self.t_cmd, self.armed, obstacle, emergency, odom_ok, self.cmd_timeout, **self.caps)
            if kind == "move":
                if self.backend == "ros":
                    self.send(self.pub_sport, SPORT_MOVE, {"x": vx, "y": vy, "z": wz})
                self.state = "move"
            elif kind == "stop":
                if self.state != "stop" or now - self.t_stop > 0.5:      # on the transition, then every 0.5 s while stopped
                    self.stop(); self.t_stop = now
                if emergency and self.state != "stop":
                    self.n_emerg += 1; self.pub_status.publish(String(data=f"emergency stop #{self.n_emerg}"))
                self.state = "stop"
            else:
                if self.state == "move":                                 # command stream ended while moving: one StopMove
                    self.stop()
                self.state = "idle"
            if self.backend == "fake":
                x, y, yaw = self.pose; c, s_ = math.cos(yaw), math.sin(yaw)
                self.pose = [x + (c * vx - s_ * vy) * self.dt, y + (s_ * vx + c * vy) * self.dt, yaw + wz * self.dt]
                h = self.pose[2] / 2.0
                self.publish_pose(self.pose[0], self.pose[1], 0.0, Quaternion(x=0.0, y=0.0, z=math.sin(h), w=math.cos(h)))

    rclpy.init(); n = Go2Driver()
    try:
        rclpy.spin(n)
    except KeyboardInterrupt:
        pass
    finally:
        for _ in range(5):          # make sure the robot stops even if a message is lost
            n.stop(); time.sleep(0.02)
        n.destroy_node(); rclpy.shutdown()


if __name__ == "__main__":
    main()
