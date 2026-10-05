#!/usr/bin/env python3
"""Worlds for the wheeled-robot condition C4 (TurtleBot 4 with camera mast): gravity on, dartsim (bullet-featherstone cannot turn
a diff drive: wheels spin in opposite directions, the body does not yaw), and the scene's collision mesh with vertex normals
(dartsim's ODE mesh loader segfaults on an OBJ without normals), at full resolution (the decimated collision mesh of the
hovering-robot worlds forms ramps between floor and walls that a wheeled robot climbs). Visual and lighting as in the unlit worlds of convert_scene.py.
  ~/miniconda3/envs/apexnav/bin/python gazebo_track/hm3d2gz/make_wheeled_worlds.py [scene_id ...]   # default: every converted scene
Safety floor: under gravity a robot drops through holes in the scanned floor (2026-10-05 smoke test: z −48 m after normal
driving on 00861), which never mattered for the hovering HabitatBot. Each world therefore gets a second static collision mesh
under the walkable navmesh (agent radius 0.18, height 0.88, climb 0.2): the navmesh triangles, subdivided to <= 0.3 m edges, each
vertex placed 3 cm below the SCANNED floor under it (ray cast onto the full-resolution collision mesh), so the net only catches a
wheel where the scan has a hole. Not the navmesh itself lowered by a constant: Habitat's default navmesh (cell height 0.2 m, also
what habitat-lab rebuilds at evaluation time) floats a median 15 cm above the scan in 00802 (3.9 cm in 00861), so "navmesh − 6 cm"
put an invisible plane ~9 cm above the floor there, which the TurtleBot rode on and wedged against (smoke v13, 2026-10-06).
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


class ScanFloor:
    """height of the scanned floor below navmesh points: vertical ray cast onto the full-resolution collision mesh"""
    def __init__(self, scene):
        import open3d as o3d
        m = o3d.io.read_triangle_mesh(f"{MODELS}/{scene}/meshes/collision_full_n.obj")
        self.rc = o3d.t.geometry.RaycastingScene(); self.rc.add_triangles(o3d.t.geometry.TriangleMesh.from_legacy(m)); self.o3d = o3d

    def below(self, P, up=0.10, reach=0.55):
        """first surface under each point P (n, 3) starting `up` above it, within `reach`; NaN where none (a hole in the scan)"""
        rays = np.concatenate([P + [0.0, 0.0, up], np.tile([0.0, 0.0, -1.0], (len(P), 1))], axis=1).astype(np.float32)
        t = self.rc.cast_rays(self.o3d.core.Tensor(rays))["t_hit"].numpy()
        return np.where(t <= reach, P[:, 2] + up - t, np.nan)


def navmesh_triangles(scene):
    import habitat_sim
    pf = habitat_sim.PathFinder(); assert pf.load_nav_mesh(f"{ROOT}/data/gazebo/navmesh/{scene}.navmesh")
    v = np.asarray(pf.build_navmesh_vertices(), dtype=np.float64)
    return np.stack([-v[:, 2], -v[:, 0], v[:, 1]], axis=1).reshape(-1, 3, 3)   # ROS frame: p_ros = (-z, -x, y) of Habitat


def subdivide(T, max_edge=0.3):
    out, todo = [], list(T)
    while todo:
        t = todo.pop()
        if max(np.linalg.norm(t[0] - t[1]), np.linalg.norm(t[1] - t[2]), np.linalg.norm(t[2] - t[0])) <= max_edge:
            out.append(t); continue
        a, b, c = t; ab, bc, ca = (a + b) / 2, (b + c) / 2, (c + a) / 2
        todo += [np.array(x) for x in ((a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca))]
    return np.array(out)


def safety_floor(scene, sf, below=0.015, edge=0.15, flat=0.025, ring_r=0.25, pit_tol=0.015):
    """The net under the walkable navmesh: navmesh triangles subdivided to <= `edge`, each vertex placed `below` the SCANNED floor
    under it (vertical ray cast onto the full-resolution scan), both windings, with normals; returns statistics.
      - pits: a vertex more than `pit_tol` below a consistent ring of scan floor `ring_r` around it (>= 6 of 8 ring points within
        `pit_tol` of the ring median) takes the
        ring's height — scan dents/holes ~0.2 m wide (00800 ep 3, 2026-10-06: a wheel dropped into a 3-7 cm dent, the TurtleBot could
        no longer turn) are bridged; a real step gives an inconsistent ring and is left alone;
      - flat triangles only (vertex heights within `flat`): a net triangle spanning a riser would be an invisible ramp; the first
        scan-based net (0.3 m triangles, no filter) stood up to 23-32 cm above the scan floor on 0.7-1.5 % of its area."""
    N = navmesh_triangles(scene)
    with open(f"{MODELS}/{scene}/meshes/navmesh_n.obj", "w") as f:   # the navmesh itself, for vertical projection in the evaluator
        f.write(f"# navmesh of {scene} in the ROS frame (make_wheeled_worlds.py)\n")
        f.writelines(f"v {a:.5f} {b:.5f} {c:.5f}\n" for a, b, c in N.reshape(-1, 3))
        f.writelines(f"f {3*i+1} {3*i+2} {3*i+3}\n" for i in range(len(N)))
    T = subdivide(N, edge); P = T.reshape(-1, 3)
    U, inv = np.unique(np.round(P, 4), axis=0, return_inverse=True); inv = inv.reshape(-1)
    fl = sf.below(U); off = U[:, 2] - fl; med = float(np.nanmedian(off))
    a = np.arange(8) * np.pi / 4; R = U[:, None, :2] + ring_r * np.stack([np.cos(a), np.sin(a)], 1)[None]
    ring = sf.below(np.concatenate([R.reshape(-1, 2), np.repeat(U[:, 2], 8)[:, None]], 1)).reshape(-1, 8)
    nv = np.isfinite(ring).sum(1)
    with np.errstate(all="ignore"):
        rmed = np.nanmedian(np.where(nv[:, None] > 0, ring, 0.0), 1); spread = np.nanmax(np.where(nv[:, None] > 0, ring, 0.0), 1) - np.nanmin(np.where(nv[:, None] > 0, ring, 0.0), 1)
    near = (np.abs(ring - rmed[:, None]) < pit_tol).sum(1)   # ring points within pit_tol of the ring median (NaN never counts)
    consistent = near >= 6    # 6 of 8: an elongated dent also lowers a ring point or two; a riser puts ~3 of 8 on the other step
    pit = consistent & ((~np.isfinite(fl)) | (fl < rmed - pit_tol))
    base = np.where(np.isfinite(fl), fl, U[:, 2] - med); base = np.where(pit, rmed, base)
    z = base - below; V = np.column_stack([U[:, :2], z])
    tri = inv.reshape(-1, 3); keep = (z[tri].max(1) - z[tri].min(1)) <= flat; tri = tri[keep]
    out = f"{MODELS}/{scene}/meshes/safety_floor_n.obj"
    with open(out, "w") as f:
        f.write(f"# safety floor: scanned floor under the navmesh of {scene}, {below} m below it, pits filled, flat triangles only "
                f"(make_wheeled_worlds.py); navmesh above scan: median {med:.3f} m; pits {int(pit.sum())}, holes {int((~np.isfinite(fl)).sum())}/{len(fl)} "
                f"vertices; dropped {int((~keep).sum())}/{len(keep)} non-flat triangles\n")
        f.writelines(f"v {x:.5f} {y:.5f} {w:.5f}\n" for x, y, w in V)
        f.write("vn 0 0 1\nvn 0 0 -1\n")
        for i, j, k in tri + 1:
            f.write(f"f {i}//1 {j}//1 {k}//1\nf {i}//2 {k}//2 {j}//2\n")
    return dict(median_offset=med, p90_offset=float(np.nanpercentile(off, 90)), holes=float((~np.isfinite(fl)).mean()),
                pits=int(pit.sum()), dropped_tris=float((~keep).mean()))


def storey_planes(scene, sf, drop=3.0, thick=0.02, pad=1.0):
    """One slab under the whole scene, `drop` below the lowest scanned floor under its navmesh: a last-resort net against runaway
    falls through the scan (00861, 2026-10-05: z -48 m), never a surface the robot can touch. A fall onto it is flagged by the
    evaluator (more than 0.6 m below the spawn height = physics fault, episode rerun). Per-storey slabs just below each storey's
    floor (and later 0.5 m below it) stood inside stairwells within robot height (up to ~4 % of walkable points in a scene) and
    were dropped; voids such as the unscanned floor under tables are kept out of reach by the evaluator's cliff guard."""
    ros = navmesh_triangles(scene); pts = ros.reshape(-1, 3)
    x0, y0 = pts[:, :2].min(axis=0) - pad; x1, y1 = pts[:, :2].max(axis=0) + pad
    fl = sf.below(subdivide(ros).reshape(-1, 3)); fl = fl[np.isfinite(fl)]
    z1 = (float(fl.min()) if len(fl) else float(pts[:, 2].min()) - 0.3) - drop; z0 = z1 - thick
    V = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    F = ((4, 5, 6), (4, 6, 7), (0, 2, 1), (0, 3, 2), (0, 1, 5), (0, 5, 4), (1, 2, 6), (1, 6, 5), (2, 3, 7), (2, 7, 6), (3, 0, 4), (3, 4, 7))
    with open(f"{MODELS}/{scene}/meshes/storey_planes_n.obj", "w") as f:
        f.write(f"# fall net of {scene}: one slab, top {z1:.2f} m = lowest scanned walkable floor - {drop} m (make_wheeled_worlds.py)\n")
        f.writelines(f"v {a:.4f} {b:.4f} {c:.4f}\n" for a, b, c in V)
        f.write("vn 0 0 1\n")
        f.writelines(f"f {a+1}//1 {b+1}//1 {c+1}//1\n" for a, b, c in F)
    return [round(z1, 2)]


def main(scenes, step="0.002"):   # 2 ms: contact blow-ups pushed the 3.3 kg robot through the floor at 4 ms (00861, 2026-10-05)
    scenes = scenes or sorted(os.path.basename(d) for d in glob.glob(f"{MODELS}/0*-*") if "_" not in os.path.basename(d) and os.path.isfile(f"{d}/meshes/collision.obj"))
    os.makedirs(WORLDS, exist_ok=True); stats = {}
    for s in scenes:
        # full-resolution collision mesh: the decimated one bridges floor and walls with large slanted triangles that a wheeled
        # robot climbs and tips over on (00861 doorway, 2026-10-05: 19 vertices per 0.8 m2 decimated vs 164 full resolution)
        src = f"{MODELS}/{s}_fullcol/meshes/collision.obj"; dst = f"{MODELS}/{s}/meshes/collision_full_n.obj"
        if not os.path.exists(dst) or os.path.getmtime(dst) < os.path.getmtime(src):
            add_normals(src, dst)
        sf = ScanFloor(s); st = safety_floor(s, sf); lv = storey_planes(s, sf)
        print(s, "navmesh above scan", {k: round(v, 3) for k, v in st.items()}, "fall net top", lv, flush=True)
        stats[s] = dict(st, storey_slab_tops=lv)
        open(f"{WORLDS}/{s}_wheeled_unlit.sdf", "w").write(WORLD.format(scene=s, step=step))
    print(f"{len(scenes)} wheeled worlds in {WORLDS}")
    import json; json.dump(stats, open(f"{ROOT}/logs/gz/navmesh_floor_offset.json", "w"), indent=1)   # per-scene navmesh height above the scan


if __name__ == "__main__":
    main(sys.argv[1:])
