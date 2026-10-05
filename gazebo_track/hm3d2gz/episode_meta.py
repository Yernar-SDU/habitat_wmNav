#!/usr/bin/env python
"""
Write per-scene episode metadata in the ROS/Gazebo frame from a Habitat ObjectNav episode file.

    python episode_meta.py --episodes data/objectnav_hm3d_v2/val/content/<scene>.json.gz --out data/gazebo/episodes

For every episode: start pose (position + yaw), category, geodesic/euclidean distance, goal object positions,
goal view points (agent positions + yaw + iou). Same Habitat->ROS transform as convert_scene.py.
"""
import argparse, gzip, json, os
import numpy as np

R = np.array([[0.0, 0.0, -1.0], [-1.0, 0.0, 0.0], [0.0, 1.0, 0.0]])
# ApexNav's detector label for each HM3D task category (vlm/Labels.py HM3D_ID_TO_NAME, indexed by category_to_task_category_id)
HM3D_ID_TO_NAME = ["chair", "bed", "potted plant", "toilet", "tv", "couch"]


def p_ros(p):
    return (R @ np.asarray(p, dtype=float)).tolist()


def yaw_from_hab_quat(q):
    """Habitat rotation quaternion [x, y, z, w] about +Y. Agent forward is -Z_hab, which maps to +X_ros.
    yaw_ros = angle about Z_ros that rotates +X_ros onto the agent's forward direction."""
    x, y, z, w = q
    # forward in Habitat frame: rotate (0,0,-1) by q
    fwd = quat_rotate([x, y, z, w], np.array([0.0, 0.0, -1.0]))
    f = R @ fwd
    return float(np.arctan2(f[1], f[0]))


def quat_rotate(q, v):
    x, y, z, w = q
    qv = np.array([x, y, z]); 
    t = 2.0 * np.cross(qv, v)
    return v + w * t + np.cross(qv, t)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--episodes", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    d = json.load(gzip.open(args.episodes))
    goals = d["goals_by_category"]
    cat2id = d.get("category_to_task_category_id", {})
    eps = []
    for idx, e in enumerate(d["episodes"]):
        key = f"{os.path.basename(e['scene_id'])}_{e['object_category']}"
        g = goals.get(key, [])
        eps.append({
            "index": idx,                      # unique within the scene file (episode_id repeats across categories in HM3D v2)
            "episode_id": e["episode_id"],
            "scene_id": e["scene_id"],
            "category": e["object_category"],
            "label": HM3D_ID_TO_NAME[cat2id[e["object_category"]]] if e["object_category"] in cat2id else e["object_category"],
            "start_position_ros": p_ros(e["start_position"]),
            "start_yaw_ros": yaw_from_hab_quat(e["start_rotation"]),
            "start_position_hab": e["start_position"], "start_rotation_hab": e["start_rotation"],
            "geodesic_distance": e["info"]["geodesic_distance"],
            "euclidean_distance": e["info"].get("euclidean_distance"),
            "goals": [{"object_id": go["object_id"], "position_ros": p_ros(go["position"]), "position_hab": go["position"],
                        "view_points_ros": [p_ros(v["agent_state"]["position"]) for v in go["view_points"]],
                        "view_points_hab": [v["agent_state"]["position"] for v in go["view_points"]]} for go in g],
        })
    scene = os.path.basename(args.episodes).replace(".json.gz", "")
    os.makedirs(args.out, exist_ok=True)
    out = os.path.join(args.out, f"{scene}.json")
    json.dump({"scene": scene, "episodes": eps}, open(out, "w"))
    print(f"{scene}: {len(eps)} episodes, categories {sorted({e['category'] for e in eps})} -> {out}")


if __name__ == "__main__":
    main()
