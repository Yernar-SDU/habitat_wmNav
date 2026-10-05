#!/usr/bin/env python
"""Record habitat-lab's episode iteration order for one scene file so ApexNav's sequential record (task No.) can be
paired with the dataset episode (index in data/gazebo/episodes/<key>.json). Run in conda env apexnav from the ApexNav root:
   python gazebo_track/analysis/habitat_order.py GLAQ4DNUx5U   -> data/gazebo/episodes/GLAQ4DNUx5U.habitat_order.json"""
import json, os, sys
import numpy as np
os.environ.setdefault("MAGNUM_LOG", "quiet"); os.environ.setdefault("HABITAT_SIM_LOG", "quiet")
ROOT = "/home/ailab/Desktop/habitat_wmNAV/habitat_wmNav"; A = f"{ROOT}/gazebo_track/third_party/ApexNav"
key = sys.argv[1]
os.chdir(A); sys.path.insert(0, A)
import habitat
from hydra import initialize_config_dir, compose
from habitat.config.default_structured_configs import HabitatConfigPlugin, register_hydra_plugin
from habitat.config.default import patch_config
register_hydra_plugin(HabitatConfigPlugin)
with initialize_config_dir(version_base=None, config_dir=f"{A}/config"):
    cfg = compose(config_name="habitat_eval_hm3dv2", overrides=[f"habitat.dataset.data_path=data/datasets/objectnav/hm3d/v2/val/content/{key}.json.gz"])
cfg = patch_config(cfg)
meta = json.load(open(f"{ROOT}/data/gazebo/episodes/{key}.json"))["episodes"]
env = habitat.Env(config=cfg.habitat)
n = len(env.episodes); order = []
for task_no in range(1, n + 1):
    env.reset(); ep = env.current_episode
    sp = np.array(ep.start_position)
    idx = min(range(len(meta)), key=lambda i: np.linalg.norm(np.array(meta[i]["start_position_hab"]) - sp) + (0 if meta[i]["category"] == ep.object_category else 10))
    order.append(dict(task_no=task_no, index=idx, episode_id=str(ep.episode_id), category=ep.object_category, start_match_m=float(np.linalg.norm(np.array(meta[idx]["start_position_hab"]) - sp))))
env.close()
out = f"{ROOT}/data/gazebo/episodes/{key}.habitat_order.json"; json.dump(order, open(out, "w"), indent=1)
print(f"{key}: {n} episodes; order (task_no->index):", [(o["task_no"], o["index"]) for o in order][:10], "... max start mismatch", max(o["start_match_m"] for o in order))
print("->", out)
