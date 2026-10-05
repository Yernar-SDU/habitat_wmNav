#!/usr/bin/env python3
"""Freeze the evaluation subset for the Gazebo transfer study: N episodes from HM3D v0.2 val, stratified by category and
spread over scenes (round-robin over scenes within each category), deterministic (seed). Writes data/gazebo/subset<N>.json:
[{scene_id, key, index, episode_id, category, label, geodesic_distance}] plus per-scene episode-index lists for run_gz_episodes.sh."""
import argparse, glob, json, os, random, collections

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--n", type=int, default=200); ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--episodes-dir", default="data/gazebo/episodes"); ap.add_argument("--out", default=None); a = ap.parse_args()
    rng = random.Random(a.seed)
    per_cat = collections.defaultdict(list)
    scene_of = {}
    for f in sorted(glob.glob(os.path.join(a.episodes_dir, "*.json"))):
        if f.endswith(".habitat_order.json"): continue
        d = json.load(open(f)); key = d["scene"]
        for e in d["episodes"]:
            sid = os.path.basename(os.path.dirname(e["scene_id"])); scene_of[key] = sid
            per_cat[e["category"]].append(dict(scene_id=sid, key=key, index=e["index"], episode_id=e["episode_id"], category=e["category"],
                                                 label=e.get("label", e["category"]), geodesic_distance=e["geodesic_distance"]))
    cats = sorted(per_cat); quota = {c: a.n // len(cats) for c in cats}
    for c in cats[: a.n - sum(quota.values())]: quota[c] += 1
    chosen = []
    for c in cats:
        by_scene = collections.defaultdict(list)
        for e in per_cat[c]: by_scene[e["key"]].append(e)
        for lst in by_scene.values(): rng.shuffle(lst)
        scenes = sorted(by_scene); rng.shuffle(scenes)
        picked = []
        while len(picked) < quota[c] and any(by_scene[s] for s in scenes):
            for s in scenes:
                if by_scene[s] and len(picked) < quota[c]: picked.append(by_scene[s].pop())
        chosen += picked
    chosen.sort(key=lambda e: (e["scene_id"], e["index"]))
    per_scene = collections.defaultdict(list)
    for e in chosen: per_scene[e["scene_id"]].append(e["index"])
    out = a.out or f"data/gazebo/subset{a.n}.json"
    json.dump(dict(n=len(chosen), seed=a.seed, episodes=chosen, per_scene={k: sorted(v) for k, v in per_scene.items()},
                   scene_keys={sid: k for k, sid in scene_of.items()}), open(out, "w"), indent=1)
    print(f"{len(chosen)} episodes over {len(per_scene)} scenes; per category:", {c: sum(e['category'] == c for e in chosen) for c in cats})
    print("episodes per scene (min/median/max):", min(map(len, per_scene.values())), sorted(map(len, per_scene.values()))[len(per_scene)//2], max(map(len, per_scene.values())))
    print("mean geodesic:", round(sum(e["geodesic_distance"] for e in chosen) / len(chosen), 2), "->", out)

if __name__ == "__main__":
    main()
