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
        <collision name="storey_planes">
          <geometry><mesh><uri>model://{scene}/meshes/storey_planes_n.obj</uri></mesh></geometry>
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


def storey_planes(scene, drop=0.06, thick=0.02, pad=0.5, min_area=5.0):
    """One thin slab per storey, under the whole storey footprint: the scans have no floor under tables and beds (not on the
    navmesh, so the navmesh safety net has holes there too) and a wheeled robot that drives under a table fell through
    (00861, three times). Storeys = navmesh height clusters with >= min_area m2, more than 1.8 m apart."""
    import habitat_sim
    pf = habitat_sim.PathFinder(); assert pf.load_nav_mesh(f"{ROOT}/data/gazebo/navmesh/{scene}.navmesh")
    v = np.asarray(pf.build_navmesh_vertices(), dtype=np.float64); ros = np.stack([-v[:, 2], -v[:, 0], v[:, 1]], axis=1).reshape(-1, 3, 3)
    zc = ros[:, :, 2].mean(axis=1); area = 0.5 * np.linalg.norm(np.cross(ros[:, 1] - ros[:, 0], ros[:, 2] - ros[:, 0]), axis=1)
    bins = np.round(zc / 0.1).astype(int); levels = []
    for b in sorted(set(bins)):
        sel = np.abs(zc - b * 0.1) < 0.15
        # true storeys only: a level within 1.8 m above the last kept one is a split level / raised area of the same storey,
        # and a slab under it would float inside the storey below it (an invisible wall for the robot body). Each slab sits
        # under the LOWEST level of its storey, so it is below everything the robot can stand on in that storey.
        if area[sel].sum() >= min_area and (not levels or b * 0.1 - levels[-1][0] > 1.8):
            levels.append((b * 0.1, sel))
    V, F = [], []
    for h, sel in levels:
        pts = ros[sel].reshape(-1, 3); x0, y0 = pts[:, :2].min(axis=0) - pad; x1, y1 = pts[:, :2].max(axis=0) + pad
        z1 = float(np.median(pts[:, 2])) - drop; z0 = z1 - thick; k = len(V)
        V += [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
        for a, b, c in ((4, 5, 6), (4, 6, 7), (0, 2, 1), (0, 3, 2), (0, 1, 5), (0, 5, 4), (1, 2, 6), (1, 6, 5), (2, 3, 7), (2, 7, 6), (3, 0, 4), (3, 4, 7)):
            F.append((k + a, k + b, k + c))
    out = f"{MODELS}/{scene}/meshes/storey_planes_n.obj"
    with open(out, "w") as f:
        f.write(f"# storey slabs of {scene}: {[round(h, 2) for h, _ in levels]} (make_wheeled_worlds.py)\n")
        f.writelines(f"v {a:.4f} {b:.4f} {c:.4f}\n" for a, b, c in V)
        f.write("vn 0 0 1\n")
        f.writelines(f"f {a+1}//1 {b+1}//1 {c+1}//1\n" for a, b, c in F)
    return [round(h, 2) for h, _ in levels]


def main(scenes, step="0.002"):   # 2 ms: contact blow-ups pushed the 3.3 kg robot through the floor at 4 ms (00861, 2026-10-05)
    scenes = scenes or sorted(os.path.basename(d) for d in glob.glob(f"{MODELS}/0*-*") if "_" not in os.path.basename(d) and os.path.isfile(f"{d}/meshes/collision.obj"))
    os.makedirs(WORLDS, exist_ok=True)
    for s in scenes:
        # full-resolution collision mesh: the decimated one bridges floor and walls with large slanted triangles that a wheeled
        # robot climbs and tips over on (00861 doorway, 2026-10-05: 19 vertices per 0.8 m2 decimated vs 164 full resolution)
        src = f"{MODELS}/{s}_fullcol/meshes/collision.obj"; dst = f"{MODELS}/{s}/meshes/collision_full_n.obj"
        if not os.path.exists(dst) or os.path.getmtime(dst) < os.path.getmtime(src):
            add_normals(src, dst)
        safety_floor(s); lv = storey_planes(s); print(s, "storeys", lv)
        open(f"{WORLDS}/{s}_wheeled_unlit.sdf", "w").write(WORLD.format(scene=s, step=step))
    print(f"{len(scenes)} wheeled worlds in {WORLDS}")


if __name__ == "__main__":
    main(sys.argv[1:])
