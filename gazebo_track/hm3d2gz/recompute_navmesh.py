#!/usr/bin/env python
"""
Recompute a scene's navmesh with the Habitat ObjectNav agent settings (radius 0.18, height 0.88) and save it,
so the geodesic service uses the same navmesh habitat-lab uses at evaluation time (the shipped .basis.navmesh
files were built with other settings and give different geodesic distances).

  conda activate apexnav
  python gazebo_track/hm3d2gz/recompute_navmesh.py --scene data/hm3d_v0.2/val/00861-GLAQ4DNUx5U/GLAQ4DNUx5U.basis.glb --out data/gazebo/navmesh
"""
import argparse, os
import habitat_sim


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scene", required=True, help="scene .glb (basis) as used by Habitat")
    ap.add_argument("--dataset-config", default="data/hm3d_v0.2/hm3d_annotated_basis.scene_dataset_config.json")
    ap.add_argument("--out", required=True)
    ap.add_argument("--radius", type=float, default=0.18); ap.add_argument("--height", type=float, default=0.88)
    ap.add_argument("--max-climb", type=float, default=0.2); ap.add_argument("--max-slope", type=float, default=45.0)
    a = ap.parse_args()
    cfg = habitat_sim.SimulatorConfiguration()
    cfg.scene_id = a.scene; cfg.scene_dataset_config_file = a.dataset_config
    cfg.enable_physics = False; cfg.create_renderer = False; cfg.gpu_device_id = 0
    agent = habitat_sim.agent.AgentConfiguration(); agent.radius = a.radius; agent.height = a.height
    sim = habitat_sim.Simulator(habitat_sim.Configuration(cfg, [agent]))
    ns = habitat_sim.NavMeshSettings(); ns.set_defaults()
    ns.agent_radius = a.radius; ns.agent_height = a.height; ns.agent_max_climb = a.max_climb; ns.agent_max_slope = a.max_slope
    ns.include_static_objects = False
    ok = sim.recompute_navmesh(sim.pathfinder, ns)
    os.makedirs(a.out, exist_ok=True)
    scene_id = os.path.basename(os.path.dirname(os.path.abspath(a.scene)))
    out = os.path.join(a.out, f"{scene_id}.navmesh")
    sim.pathfinder.save_nav_mesh(out)
    lo, hi = sim.pathfinder.get_bounds()
    print(f"recomputed={ok} navigable_area={sim.pathfinder.navigable_area:.1f} m2 bounds lo={[round(float(x),2) for x in lo]} hi={[round(float(x),2) for x in hi]} -> {out}")
    sim.close()


if __name__ == "__main__":
    main()
