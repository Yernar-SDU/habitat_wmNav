#!/usr/bin/env python3
"""Worlds for the wheeled-robot condition C4 (TurtleBot 4 with camera mast): gravity on, dartsim (bullet-featherstone cannot turn
a diff drive: wheels spin in opposite directions, the body does not yaw), and the scene's collision mesh with vertex normals
(dartsim's ODE mesh loader segfaults on an OBJ without normals). Visual and lighting as in the unlit worlds of convert_scene.py.
  python3 gazebo_track/hm3d2gz/make_wheeled_worlds.py [scene_id ...]       # default: every converted scene
Writes data/gazebo/models/<scene>/meshes/collision_n.obj and data/gazebo/worlds/<scene>_wheeled_unlit.sdf (world name
<scene>_wheeled; run_gz_episodes.sh selects it with ROBOT_MODEL=turtlebot4_mast). Both are HM3D-derived: never committed."""
import glob, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from add_obj_normals import main as add_normals

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MODELS, WORLDS = f"{ROOT}/data/gazebo/models", f"{ROOT}/data/gazebo/worlds"

WORLD = """<?xml version="1.0"?>
<sdf version="1.9">
  <world name="{scene}_wheeled">
    <gravity>0 0 -9.81</gravity>
    <physics name="4ms" type="ignored">
      <max_step_size>{step}</max_step_size>
      <real_time_factor>1.0</real_time_factor>
    </physics>
    <plugin filename="gz-sim-physics-system" name="gz::sim::systems::Physics">
      <engine><filename>gz-physics-dartsim-plugin</filename></engine>
    </plugin>
    <plugin filename="gz-sim-sensors-system" name="gz::sim::systems::Sensors"><render_engine>ogre2</render_engine></plugin>
    <plugin filename="gz-sim-user-commands-system" name="gz::sim::systems::UserCommands"/>
    <plugin filename="gz-sim-scene-broadcaster-system" name="gz::sim::systems::SceneBroadcaster"/>
    <plugin filename="gz-sim-contact-system" name="gz::sim::systems::Contact"/>
    <scene>
      <ambient>1 1 1 1</ambient>
      <background>0.7 0.7 0.7 1</background>
      <shadows>false</shadows>
    </scene>
    <model name="{scene}">
      <static>true</static>
      <link name="scene">
        <visual name="visual"><geometry><mesh><uri>model://{scene}/meshes/visual.glb</uri></mesh></geometry></visual>
        <collision name="collision">
          <geometry><mesh><uri>model://{scene}/meshes/collision_n.obj</uri></mesh></geometry>
          <surface><friction><ode><mu>0.8</mu><mu2>0.8</mu2></ode></friction></surface>
        </collision>
      </link>
    </model>
  </world>
</sdf>
"""


def main(scenes, step="0.004"):
    scenes = scenes or sorted(os.path.basename(d) for d in glob.glob(f"{MODELS}/0*-*") if "_" not in os.path.basename(d) and os.path.isfile(f"{d}/meshes/collision.obj"))
    os.makedirs(WORLDS, exist_ok=True)
    for s in scenes:
        src = f"{MODELS}/{s}/meshes/collision.obj"; dst = src.replace(".obj", "_n.obj")
        if not os.path.exists(dst) or os.path.getmtime(dst) < os.path.getmtime(src):
            add_normals(src, dst)
        open(f"{WORLDS}/{s}_wheeled_unlit.sdf", "w").write(WORLD.format(scene=s, step=step))
    print(f"{len(scenes)} wheeled worlds in {WORLDS}")


if __name__ == "__main__":
    main(sys.argv[1:])
