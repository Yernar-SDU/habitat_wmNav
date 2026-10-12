#!/usr/bin/env python
"""Metric parity on the whole frozen subset: habitat-lab's `distance_to_goal` at episode reset (ApexNav's own evaluation config,
habitat_eval_hm3dv2: agent radius 0.18 m, habitat-lab recomputes the navmesh for the agent) against our geodesic service on the
navmesh from hm3d2gz/recompute_navmesh.py (data/gazebo/navmesh/<scene>.navmesh), from the same start to the same goal view points.
The evaluator's success test and distance-to-goal use that service, so equal distances mean Gazebo success uses Habitat's criterion.
Needs the geodesic service (unit gz-geodesic, :8765). Runs in conda env apexnav (habitat-lab 0.3.1, habitat-sim):
   python gazebo_track/analysis/geodesic_parity.py      -> logs/gz/geodesic_parity.csv + summary"""
import csv, json, math, os, sys, urllib.request
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
A = f"{ROOT}/gazebo_track/third_party/ApexNav"; os.chdir(A); sys.path.insert(0, A)   # ApexNav's config uses paths relative to its folder
from habitat.config.default_structured_configs import HabitatConfigPlugin, register_hydra_plugin
register_hydra_plugin(HabitatConfigPlugin)
from hydra import initialize_config_dir, compose
import habitat
from habitat.config.default import patch_config


def service(navmesh, start, targets):
    req = urllib.request.Request("http://localhost:8765/geodesic", data=json.dumps(dict(navmesh=navmesh, from_hab=start, to_hab=targets)).encode(),
                                 headers={"Content-Type": "application/json"})
    return json.loads(urllib.request.urlopen(req, timeout=120).read())["distance"]


def main():
    sub = json.load(open(f"{ROOT}/data/gazebo/subset200.json")); rows = []
    want = {}
    for e in sub["episodes"]: want.setdefault(e["scene_id"], []).append(e)   # episode_id repeats within a scene: match by index
    for scene, eps in sorted(want.items()):
        with initialize_config_dir(version_base=None, config_dir=f"{A}/config"):
            cfg = patch_config(compose(config_name="habitat_eval_hm3dv2"))   # fills agents_order etc., as habitat.get_config does
        with habitat.config.read_write(cfg): cfg.habitat.dataset.content_scenes = [sub["scene_keys"][scene]]   # content files are named by scene key
        env = habitat.Env(config=cfg)
        for s in eps:
            ep = env.episodes[s["index"]]   # the subset's index = position in the scene's episode list (ApexNav's iteration order)
            assert ep.object_category == s["category"] or s["category"] in ep.object_category, (scene, s["index"], ep.object_category, s["category"])
            env.episode_iterator = iter([ep]); env.reset()
            hab = float(env.get_metrics()["distance_to_goal"])
            targets = [list(map(float, vp.agent_state.position)) for g in ep.goals for vp in g.view_points]
            ours = service(f"{ROOT}/data/gazebo/navmesh/{scene}.navmesh", list(map(float, ep.start_position)), targets)
            rows.append(dict(scene=scene, index=s["index"], episode_id=ep.episode_id, category=s["category"], habitat_lab=round(hab, 4),
                             ours=round(ours, 4) if ours is not None else None, diff=round(ours - hab, 4) if ours is not None else None,
                             info_geodesic=round(float(ep.info["geodesic_distance"]), 4)))
            print(scene[:5], s["index"], f"habitat-lab {hab:.3f}  ours {ours if ours is None else round(ours, 3)}", flush=True)
        env.close()
    out = f"{ROOT}/logs/gz/geodesic_parity.csv"
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    d = [abs(r["diff"]) for r in rows if r["diff"] is not None]
    print(f"\n{len(rows)} episodes; |ours - habitat-lab|: max {max(d):.4f} m, within 1 mm {sum(x <= 0.001 for x in d)}, within 1 cm "
          f"{sum(x <= 0.01 for x in d)}, unreachable in ours {sum(r['ours'] is None for r in rows)}  -> {out}")


if __name__ == "__main__":
    main()
