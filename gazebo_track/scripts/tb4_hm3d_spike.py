#!/usr/bin/env python3
"""TurtleBot physics spike on a real HM3D scene (plan step D3b/c): does the engine load the scan's collision mesh with a wheeled,
gravity-loaded robot on it, and can the robot drive and turn? Runs INSIDE the apexnav-jazzy container:
  bash gazebo_track/scripts/tb4_spike.sh --hm3d <scene_id> <episode_index> <engine: dartsim|bullet-featherstone>
Builds a temporary world (scene model + gravity + TurtleBot at the episode start), then drives: settle, 2 s forward, 2 s turn,
3 s forward. Writes /repo/logs/gz/tb4_spike/hm3d_<scene>_<engine>.json."""
import json, math, os, subprocess, sys, time
import rclpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tb4_spike import Spike, OUT

scene, ep_idx, engine = sys.argv[1], int(sys.argv[2]), sys.argv[3]
key = scene.split("-", 1)[1]
ep = json.load(open(f"/repo/data/gazebo/episodes/{key}.json"))["episodes"][ep_idx]
(x, y, z), yaw = ep["start_position_ros"], ep["start_yaw_ros"]
# dartsim needs a collision mesh with normals (hm3d2gz/add_obj_normals.py); physics only, so no visual
M = f"/repo/data/gazebo/models/{scene}/meshes"   # same collision set as the wheeled worlds (make_wheeled_worlds.py)
scene_model = (f'<model name="{scene}"><static>true</static><link name="l">' + "".join(
                   f'<collision name="c{i}"><geometry><mesh><uri>file://{M}/{f}</uri></mesh></geometry></collision>'
                   for i, f in enumerate(("collision_full_n.obj", "safety_floor_n.obj", "storey_planes_n.obj"))) + '</link></model>'
               if engine == "dartsim" else f"<include><uri>model://{scene}</uri></include>")
world = f"""<?xml version="1.0"?>
<sdf version="1.9">
  <world name="{scene}">
    <gravity>0 0 -9.81</gravity>
    <physics name="dt" type="ignored"><max_step_size>0.002</max_step_size><real_time_factor>1.0</real_time_factor></physics>
    <plugin filename="gz-sim-physics-system" name="gz::sim::systems::Physics"><engine><filename>gz-physics-{engine}-plugin</filename></engine></plugin>
    <plugin filename="gz-sim-user-commands-system" name="gz::sim::systems::UserCommands"/>
    <plugin filename="gz-sim-scene-broadcaster-system" name="gz::sim::systems::SceneBroadcaster"/>
    <plugin filename="gz-sim-contact-system" name="gz::sim::systems::Contact"/>
    {scene_model}
    <include><uri>file:///repo/gazebo_track/habitatbot_description/models/turtlebot4_mast</uri><name>habitatbot</name>
      <pose>{x} {y} {z + 0.01} 0 0 {yaw}</pose></include>
  </world>
</sdf>
"""
wf = f"{OUT}/hm3d_{scene}_{engine}.sdf"; open(wf, "w").write(world)
env = dict(os.environ, GZ_SIM_RESOURCE_PATH="/repo/data/gazebo/models:" + os.environ.get("GZ_SIM_RESOURCE_PATH", ""))
log = open(f"{OUT}/hm3d_{scene}_{engine}_server.log", "w")
sim = subprocess.Popen(["gz", "sim", "-s", "-r", "--headless-rendering", wf], stdout=log, stderr=log, env=env)
bridge = subprocess.Popen(["ros2", "run", "ros_gz_bridge", "parameter_bridge", "/habitatbot/cmd_vel@geometry_msgs/msg/Twist]gz.msgs.Twist",
                           "/model/habitatbot/pose@tf2_msgs/msg/TFMessage[gz.msgs.Pose_V", "/habitatbot/joint_states@sensor_msgs/msg/JointState[gz.msgs.Model"],
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
rclpy.init(); n = Spike(); res = dict(scene=scene, episode=ep_idx, engine=engine, start=[x, y, z, yaw], tests={})
try:
    t0 = time.time()
    while n.p is None and time.time() - t0 < 180 and sim.poll() is None: n.spin_for(0.5)
    res["load_s"] = round(time.time() - t0, 1); res["server_alive_after_load"] = sim.poll() is None
    if n.p is None:
        res["error"] = f"no pose (server exit code {sim.poll()})"
    else:
        n.spin_for(4.0); p0 = dict(n.p); res["settled"] = p0; print("settled", {k: round(v, 3) for k, v in p0.items()}, flush=True)
        res["tests"]["settle_dz"] = p0["z"] - z
        if os.environ.get("TURN_TEST"):   # N in-place 30 deg turns (0.8 rad/s), pose after each: does the body drift / wedge?
            turns = []
            for k in range(int(os.environ["TURN_TEST"])):
                pa = dict(n.p); n.drive(0.0, 0.8, 0.655); n.drive(0.0, 0.0, 0.4); pb = dict(n.p)
                t = dict(dyaw=math.atan2(math.sin(pb["yaw"] - pa["yaw"]), math.cos(pb["yaw"] - pa["yaw"])), dxy=math.hypot(pb["x"] - pa["x"], pb["y"] - pa["y"]),
                         z=pb["z"], pitch=pb["pitch"], wheels=dict(n.wheels))
                turns.append(t); print("turn", k, {a: (round(b, 3) if isinstance(b, float) else b) for a, b in t.items()}, flush=True)
            res["tests"]["turns"] = turns
        wv = n.drive(0.2, 0.0, 2.0); p1 = dict(n.p); res["tests"]["forward"] = dict(d=math.hypot(p1["x"] - p0["x"], p1["y"] - p0["y"]), wheel_vel=wv, pitch=p1["pitch"])
        wv = n.drive(0.0, 0.8, 2.0); p2 = dict(n.p)
        res["tests"]["turn"] = dict(dyaw=math.atan2(math.sin(p2["yaw"] - p1["yaw"]), math.cos(p2["yaw"] - p1["yaw"])), dxy=math.hypot(p2["x"] - p1["x"], p2["y"] - p1["y"]), wheel_vel=wv)
        wv = n.drive(0.2, 0.0, 3.0); p3 = dict(n.p); res["tests"]["forward2"] = dict(d=math.hypot(p3["x"] - p2["x"], p3["y"] - p2["y"]), z=p3["z"], pitch=p3["pitch"])
    res["server_alive_at_end"] = sim.poll() is None
    print(json.dumps(res, indent=None, default=lambda o: round(o, 3) if isinstance(o, float) else str(o)), flush=True)
finally:
    json.dump(res, open(f"{OUT}/hm3d_{scene}_{engine}.json", "w"), indent=1)
    for proc in (bridge, sim):
        proc.terminate()
        try: proc.wait(10)
        except Exception: proc.kill()
    rclpy.shutdown()
