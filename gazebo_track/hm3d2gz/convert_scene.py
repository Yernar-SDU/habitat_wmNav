#!/usr/bin/env python
"""
HM3D (Habitat, Y-up, .glb with embedded JPEG textures) -> Gazebo Harmonic static model + world (Z-up).

Frame conventions (verified on 00861 against the navmesh, 2026-09-14):
  * HM3D .glb files are stored Z-up. habitat-sim rotates them on load (stage up=[0,0,1]) into its Y-up frame:
        p_hab = (x_glb, z_glb, -y_glb)
  * ApexNav's habitat2ros bridge maps Habitat to ROS:  p_ros = (-z_hab, -x_hab, y_hab)
  * Composed, the mesh goes GLB -> ROS with a pure -90 deg yaw (Z stays up):  p_ros = (y_glb, -x_glb, z_glb)
Episode metadata (episode_meta.py) uses the Habitat -> ROS map; the mesh uses GLB -> ROS. Both land in the same ROS frame.

Outputs (under --out/<scene_id>/):
    model.config, model.sdf, meshes/visual.glb, meshes/collision.obj, scene_info.json
and --out/../worlds/<scene_id>.sdf (world including the static scene model, lights and physics settings).

Usage:
    python convert_scene.py --glb data/.../00800-TEEsavR23oF/TEEsavR23oF.glb --out data/gazebo/models [--lit] [--decimate 200000]
"""
import argparse, json, os, shutil, sys, time
import numpy as np
import trimesh

# GLB storage frame (Z-up) -> ROS: (x', y', z') = (y, -x, z)
R_GLB2ROS = np.array([[0.0, 1.0, 0.0],
                      [-1.0, 0.0, 0.0],
                      [0.0, 0.0, 1.0]])
T_GLB2ROS = np.eye(4); T_GLB2ROS[:3, :3] = R_GLB2ROS
# Habitat (Y-up) -> ROS, for reference / episode metadata: (x', y', z') = (-z, -x, y)
R_HAB2ROS = np.array([[0.0, 0.0, -1.0], [-1.0, 0.0, 0.0], [0.0, 1.0, 0.0]])


def load_scene(glb_path):
    t0 = time.time()
    scene = trimesh.load(glb_path, force="scene", process=False)
    n_geom = len(scene.geometry)
    n_faces = sum(g.faces.shape[0] for g in scene.geometry.values())
    print(f"loaded {os.path.basename(glb_path)}: {n_geom} geometries, {n_faces} faces in {time.time()-t0:.1f}s")
    return scene


def to_ros_frame(scene):
    """Apply the fixed GLB(Z-up)->ROS yaw to the whole scene graph."""
    scene.apply_transform(T_GLB2ROS)
    return scene


def export_visual(scene, out_dir):
    """Export the textured visual mesh as GLB (Gazebo Harmonic / ogre2 loads GLB with embedded textures)."""
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "visual.glb")
    scene.export(path)
    print(f"visual mesh -> {path} ({os.path.getsize(path)/1e6:.1f} MB)")
    return path


def export_collision(scene, out_dir, target_faces):
    """Merge all geometry, decimate, export as OBJ for a static <collision><mesh>.
    Static scenes may use concave triangle meshes directly (no convex decomposition needed)."""
    merged = trimesh.util.concatenate([g.copy() for g in scene.dump(concatenate=False)]) if hasattr(scene, "dump") else scene.dump(concatenate=True)
    merged = merged if isinstance(merged, trimesh.Trimesh) else trimesh.util.concatenate(merged)
    merged.merge_vertices()
    n0 = merged.faces.shape[0]
    if target_faces and n0 > target_faces:
        try:
            import open3d as o3d
            m = o3d.geometry.TriangleMesh(o3d.utility.Vector3dVector(merged.vertices), o3d.utility.Vector3iVector(merged.faces))
            m = m.simplify_quadric_decimation(target_number_of_triangles=int(target_faces))
            m.remove_degenerate_triangles(); m.remove_duplicated_triangles(); m.remove_unreferenced_vertices()
            merged = trimesh.Trimesh(np.asarray(m.vertices), np.asarray(m.triangles), process=False)
        except Exception as e:  # fall back to trimesh's own decimation
            print("open3d decimation failed, using trimesh:", e)
            merged = merged.simplify_quadric_decimation(face_count=int(target_faces))
    # clean up for physics engines: drop degenerate/duplicate faces and unreferenced vertices
    merged.update_faces(merged.nondegenerate_faces()); merged.update_faces(merged.unique_faces()); merged.remove_unreferenced_vertices()
    path = os.path.join(out_dir, "collision.obj")
    merged.export(path)
    print(f"collision mesh -> {path}: {n0} -> {merged.faces.shape[0]} faces")
    return path, merged


def write_model(model_dir, scene_id, lit):
    # No <material> override: an SDF material replaces the GLB's own textured materials in gz-sim.
    # "Unlit" is achieved at world level (ambient 1, no lights, no shadows) so baked HM3D textures show flat, like Habitat.
    material = ""
    sdf = f"""<?xml version="1.0"?>
<sdf version="1.9">
  <model name="{scene_id}">
    <static>true</static>
    <link name="scene">
      <visual name="visual">
        <geometry><mesh><uri>model://{scene_id}/meshes/visual.glb</uri></mesh></geometry>{material}
      </visual>
      <collision name="collision">
        <geometry><mesh><uri>model://{scene_id}/meshes/collision.obj</uri></mesh></geometry>
        <surface><friction><ode><mu>0.8</mu><mu2>0.8</mu2></ode></friction></surface>
      </collision>
    </link>
  </model>
</sdf>
"""
    cfg = f"""<?xml version="1.0"?>
<model>
  <name>{scene_id}</name>
  <version>1.0</version>
  <sdf version="1.9">model.sdf</sdf>
  <description>HM3D v0.2 scene {scene_id}, converted from Habitat (Y-up) to ROS/Gazebo (Z-up). Research use only (HM3D licence).</description>
</model>
"""
    open(os.path.join(model_dir, "model.sdf"), "w").write(sdf)
    open(os.path.join(model_dir, "model.config"), "w").write(cfg)


def write_world(worlds_dir, scene_id, lit, engine="bullet-featherstone", rtf=1.0, gravity="0 0 0"):
    os.makedirs(worlds_dir, exist_ok=True)
    light = """
    <light type="directional" name="sun">
      <cast_shadows>false</cast_shadows>
      <pose>0 0 10 0 0 0</pose>
      <diffuse>0.9 0.9 0.9 1</diffuse><specular>0.1 0.1 0.1 1</specular>
      <direction>-0.3 0.2 -0.9</direction>
    </light>""" if lit else ""
    world = f"""<?xml version="1.0"?>
<sdf version="1.9">
  <world name="{scene_id}">
    <gravity>{gravity}</gravity>
    <physics name="4ms" type="ignored">
      <max_step_size>0.004</max_step_size>
      <real_time_factor>{rtf}</real_time_factor>
    </physics>
    <plugin filename="gz-sim-physics-system" name="gz::sim::systems::Physics">
      <engine><filename>gz-physics-{engine}-plugin</filename></engine>
    </plugin>
    <plugin filename="gz-sim-sensors-system" name="gz::sim::systems::Sensors"><render_engine>ogre2</render_engine></plugin>
    <plugin filename="gz-sim-user-commands-system" name="gz::sim::systems::UserCommands"/>
    <plugin filename="gz-sim-scene-broadcaster-system" name="gz::sim::systems::SceneBroadcaster"/>
    <plugin filename="gz-sim-contact-system" name="gz::sim::systems::Contact"/>
    <scene>
      <ambient>{'0.4 0.4 0.4 1' if lit else '1 1 1 1'}</ambient>
      <background>0.7 0.7 0.7 1</background>
      <shadows>false</shadows>
    </scene>{light}
    <include><uri>model://{scene_id}</uri></include>
  </world>
</sdf>
"""
    suffix = ("" if lit else "_unlit") + ("" if engine == "bullet-featherstone" else f"_{engine}")
    path = os.path.join(worlds_dir, f"{scene_id}{suffix}.sdf")
    open(path, "w").write(world)
    return path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--glb", required=True, help="HM3D <scene>.glb (plain textures, not .basis.glb)")
    ap.add_argument("--out", required=True, help="models output dir (worlds go to <out>/../worlds)")
    ap.add_argument("--decimate", type=int, default=200000, help="target collision faces (0 = keep)")
    ap.add_argument("--lit", action="store_true", help="also write the lit (PBR shading) variant world")
    ap.add_argument("--model-suffix", default="", help="append to the model/world name (e.g. _fullcol) to keep variants side by side")
    ap.add_argument("--gravity", default="0 0 0", help="world gravity; default zero so the kinematic robot hovers at navmesh height like Habitat (use '0 0 -9.81' for dynamics)")
    ap.add_argument("--rtf", type=float, default=1.0, help="real-time factor target (0 = as fast as possible)")
    ap.add_argument("--skip-meshes", action="store_true", help="only (re)write model.sdf / world files")
    ap.add_argument("--engine", default="bullet-featherstone", help="gz-physics engine: bullet-featherstone (default) | dartsim | bullet")
    args = ap.parse_args()

    scene_dir = os.path.dirname(os.path.abspath(args.glb))
    scene_id = os.path.basename(scene_dir) + args.model_suffix   # e.g. 00800-TEEsavR23oF[_fullcol]
    model_dir = os.path.join(args.out, scene_id)
    meshes_dir = os.path.join(model_dir, "meshes")
    os.makedirs(meshes_dir, exist_ok=True)

    if args.skip_meshes:
        prev = json.load(open(os.path.join(model_dir, "scene_info.json")))
        bounds = np.array([prev["bounds_ros_min"], prev["bounds_ros_max"]]); coll_faces = prev["collision_faces"]
    else:
        scene = to_ros_frame(load_scene(args.glb))
        bounds = scene.bounds
        export_visual(scene, meshes_dir)
        _, coll = export_collision(scene, meshes_dir, args.decimate); coll_faces = int(coll.faces.shape[0])
    write_model(model_dir, scene_id, lit=False)
    worlds_dir = os.path.join(os.path.dirname(os.path.abspath(args.out)), "worlds")
    world_unlit = write_world(worlds_dir, scene_id, lit=False, engine=args.engine, rtf=args.rtf, gravity=args.gravity)
    world_lit = write_world(worlds_dir, scene_id, lit=True, engine=args.engine, rtf=args.rtf, gravity=args.gravity) if args.lit else None

    navmesh = [f for f in os.listdir(scene_dir) if f.endswith(".navmesh")]
    info = {
        "scene_id": scene_id,
        "source_glb": os.path.abspath(args.glb),
        "navmesh": os.path.join(scene_dir, navmesh[0]) if navmesh else None,
        "frame": "ROS Z-up; mesh: p_ros = (y_glb, -x_glb, z_glb); episodes: p_ros = (-z_hab, -x_hab, y_hab)", "physics_engine": args.engine,
        "bounds_ros_min": bounds[0].tolist(), "bounds_ros_max": bounds[1].tolist(),
        "collision_faces": coll_faces,
        "worlds": {"unlit": world_unlit, "lit": world_lit},
    }
    json.dump(info, open(os.path.join(model_dir, "scene_info.json"), "w"), indent=2)
    print("bounds (ROS):", np.round(bounds, 2).tolist())
    print("done:", model_dir)


if __name__ == "__main__":
    main()
