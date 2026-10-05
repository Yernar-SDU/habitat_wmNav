#!/usr/bin/env python3
"""Worlds for the wheeled-robot condition C4 (TurtleBot 4 with camera mast): gravity on, dartsim (bullet-featherstone cannot turn
a diff drive: wheels spin in opposite directions, the body does not yaw), and the scene's collision mesh with vertex normals
(dartsim's ODE mesh loader segfaults on an OBJ without normals), at full resolution (the decimated collision mesh of the
hovering-robot worlds forms ramps between floor and walls that a wheeled robot climbs). Visual and lighting as in the unlit worlds of convert_scene.py.
  ~/miniconda3/envs/apexnav/bin/python gazebo_track/hm3d2gz/make_wheeled_worlds.py [scene_id ...]   # default: every converted scene
Safety floor: under gravity a robot drops through holes in the scanned floor (2026-10-05 smoke test: z −48 m after normal
driving on 00861), which never mattered for the hovering HabitatBot. Each world therefore gets a second static collision mesh,
the walkable navmesh (agent radius 0.18, height 0.88, climb 0.2) lowered by 6 cm — the navmesh sits ≈ 3.6 cm above the scanned
floor, so the net is ≈ 2.4 cm below it and only catches a wheel where the scan has a hole.
Writes data/gazebo/models/<scene>/meshes/collision_n.obj and data/gazebo/worlds/<scene>_wheeled_unlit.sdf (world name
<scene>_wheeled; run_gz_episodes.sh selects it with ROBOT_MODEL=turtlebot4_mast). Both are HM3D-derived: never committed."""
import glob, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from add_obj_normals import main as add_normals

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MODELS, WORLDS = f"{ROOT}/data/gazebo/models", f"{ROOT}/data/gazebo/worlds"

WORLD = """<?xml version="1.0"?>
<sdf version="1.9">
  <world name="{scene}_wheeled">
    <gravity>0 0 -9.81</gravity>
    <physics name="dt" type="ignored">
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
          <geometry><mesh><uri>model://{scene}/meshes/collision_full_n.obj</uri></mesh></geometry>
          <surface><friction><ode><mu>0.8</mu><mu2>0.8</mu2></ode></friction></surface>
        </collision>
        <collision name="safety_floor">
          <geometry><mesh><uri>model://{scene}/meshes/safety_floor_n.obj</uri></mesh></geometry>
          <surface><friction><ode><mu>0.8</mu><mu2>0.8</mu2></ode></friction></surface>
        </collision>
      </link>
    </model>
  </world>
</sdf>
"""


def safety_floor(scene, drop=0.06):
    """navmesh triangles in the ROS frame (p_ros = (-z, -x, y) of Habitat), lowered by `drop`, both windings, with normals"""
    import habitat_sim
    pf = habitat_sim.PathFinder(); assert pf.load_nav_mesh(f"{ROOT}/data/gazebo/navmesh/{scene}.navmesh")
    v = np.asarray(pf.build_navmesh_vertices(), dtype=np.float64)
    ros = np.stack([-v[:, 2], -v[:, 0], v[:, 1] - drop], axis=1)
    tri = np.arange(len(ros)).reshape(-1, 3)
    out = f"{MODELS}/{scene}/meshes/safety_floor_n.obj"
    with open(out, "w") as f:
        f.write(f"# safety floor: navmesh of {scene} lowered by {drop} m (make_wheeled_worlds.py)\n")
        f.writelines(f"v {a:.5f} {b:.5f} {c:.5f}\n" for a, b, c in ros)
        f.write("vn 0 0 1\nvn 0 0 -1\n")
        for a, b, c in tri + 1:
            f.write(f"f {a}//1 {b}//1 {c}//1\nf {a}//2 {c}//2 {b}//2\n")
    return len(tri)


def main(scenes, step="0.002"):   # 2 ms: contact blow-ups pushed the 3.3 kg robot through the floor at 4 ms (00861, 2026-10-05)
    scenes = scenes or sorted(os.path.basename(d) for d in glob.glob(f"{MODELS}/0*-*") if "_" not in os.path.basename(d) and os.path.isfile(f"{d}/meshes/collision.obj"))
    os.makedirs(WORLDS, exist_ok=True)
    for s in scenes:
        # full-resolution collision mesh: the decimated one bridges floor and walls with large slanted triangles that a wheeled
        # robot climbs and tips over on (00861 doorway, 2026-10-05: 19 vertices per 0.8 m2 decimated vs 164 full resolution)
        src = f"{MODELS}/{s}_fullcol/meshes/collision.obj"; dst = f"{MODELS}/{s}/meshes/collision_full_n.obj"
        if not os.path.exists(dst) or os.path.getmtime(dst) < os.path.getmtime(src):
            add_normals(src, dst)
        safety_floor(s)
        open(f"{WORLDS}/{s}_wheeled_unlit.sdf", "w").write(WORLD.format(scene=s, step=step))
    print(f"{len(scenes)} wheeled worlds in {WORLDS}")


if __name__ == "__main__":
    main(sys.argv[1:])
