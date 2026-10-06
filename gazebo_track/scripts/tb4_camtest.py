#!/usr/bin/env python3
"""Does the robot see itself? Flat green floor, a red wall 3 m ahead, the robot model, camera tilted to each requested angle;
saves one RGB frame per angle to /repo/logs/gz/camtest/<tag>_tilt<deg>.png. Runs INSIDE the apexnav-jazzy container:
  python3 /repo/gazebo_track/scripts/tb4_camtest.py <model.sdf> <tag> [tilt_rad ...]"""
import os, subprocess, sys, time
import numpy as np, rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
from std_msgs.msg import Float64

model, tag = sys.argv[1], sys.argv[2]; tilts = [float(x) for x in sys.argv[3:]] or [0.0, 0.524]
OUT = "/repo/logs/gz/camtest"; os.makedirs(OUT, exist_ok=True)
world = f"""<?xml version="1.0"?><sdf version="1.9"><world name="camtest">
<gravity>0 0 -9.81</gravity><physics name="dt" type="ignored"><max_step_size>0.002</max_step_size><real_time_factor>1.0</real_time_factor></physics>
<plugin filename="gz-sim-physics-system" name="gz::sim::systems::Physics"><engine><filename>gz-physics-dartsim-plugin</filename></engine></plugin>
<plugin filename="gz-sim-sensors-system" name="gz::sim::systems::Sensors"><render_engine>ogre2</render_engine></plugin>
<plugin filename="gz-sim-user-commands-system" name="gz::sim::systems::UserCommands"/>
<plugin filename="gz-sim-scene-broadcaster-system" name="gz::sim::systems::SceneBroadcaster"/>
<light type="directional" name="sun"><pose>0 0 10 0 0 0</pose><diffuse>0.9 0.9 0.9 1</diffuse><direction>-0.3 0.2 -1</direction></light>
<model name="floor"><static>true</static><pose>0 0 -0.05 0 0 0</pose><link name="l"><collision name="c"><geometry><box><size>40 40 0.1</size></box></geometry></collision>
<visual name="v"><geometry><box><size>40 40 0.1</size></box></geometry><material><ambient>0.2 0.35 0.25 1</ambient><diffuse>0.2 0.35 0.25 1</diffuse></material></visual></link></model>
<model name="wall"><static>true</static><pose>3 0 0.5 0 0 0</pose><link name="l"><visual name="v"><geometry><box><size>0.1 3 1</size></box></geometry><material><ambient>0.6 0.2 0.2 1</ambient><diffuse>0.6 0.2 0.2 1</diffuse></material></visual></link></model>
<include><uri>file://{os.path.dirname(model)}</uri><name>habitatbot</name><pose>0 0 0.01 0 0 0</pose></include>
</world></sdf>"""
wf = f"{OUT}/camtest_{tag}.sdf"; open(wf, "w").write(world)
log = open(f"{OUT}/camtest_{tag}_server.log", "w")
sim = subprocess.Popen(["gz", "sim", "-s", "-r", "--headless-rendering", wf], stdout=log, stderr=log)
br = subprocess.Popen(["ros2", "run", "ros_gz_bridge", "parameter_bridge", "/habitatbot/camera/image@sensor_msgs/msg/Image[gz.msgs.Image",
                       "/habitatbot/chase/image@sensor_msgs/msg/Image[gz.msgs.Image",
                       "/habitatbot/camera_tilt/cmd_pos@std_msgs/msg/Float64]gz.msgs.Double"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
rclpy.init(); n = Node("camtest"); last = {}
n.create_subscription(Image, "/habitatbot/camera/image", lambda m: last.__setitem__("img", m), 5)
n.create_subscription(Image, "/habitatbot/chase/image", lambda m: last.__setitem__("chase", m), 5)   # chase-camera models only
pub = n.create_publisher(Float64, "/habitatbot/camera_tilt/cmd_pos", 10)


def spin(s):
    end = time.time() + s
    while time.time() < end:
        rclpy.spin_once(n, timeout_sec=0.02)


try:
    t0 = time.time()
    while "img" not in last and time.time() - t0 < 120:
        spin(0.5)
    for t in tilts:
        for _ in range(60):
            pub.publish(Float64(data=t)); spin(0.05)
        last.pop("img", None); spin(1.0)
        m = last.get("img")
        if m is None:
            print("no image at tilt", t, flush=True); continue
        rgb = np.frombuffer(bytes(m.data), np.uint8).reshape(m.height, m.width, 3)
        path = f"{OUT}/{tag}_tilt{round(np.degrees(t))}.png"
        try:
            import cv2; cv2.imwrite(path, rgb[:, :, ::-1])
        except Exception:
            from PIL import Image as P; P.fromarray(rgb).save(path)
        print("saved", path, flush=True)
    m = last.get("chase")
    if m is not None:   # third-person view (chase variants)
        rgb = np.frombuffer(bytes(m.data), np.uint8).reshape(m.height, m.width, 3)
        from PIL import Image as P; P.fromarray(rgb).save(f"{OUT}/{tag}_chase.png"); print("saved chase view", flush=True)
finally:
    br.terminate(); sim.terminate(); rclpy.shutdown()
