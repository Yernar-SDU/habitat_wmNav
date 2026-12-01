#!/usr/bin/env python3
"""Copy of the frozen 200-episode ObjectNav subset that carries the benchmark's episode key, for the native habitat-lab evaluations.

The record writer needs subset200.json's `index` (the episode's position in the full v0.2 val content file). habitat-lab's
ObjectNav loader overwrites episode_id with the position inside the (filtered) content file, so the key is stored in
episode.info["subset_index"] (read by native_common's measure) and, for readability, as episode_id = str(index); the original
id is kept in info["orig_episode_id"]. Nothing else changes: same episodes, same order, same goals, same start poses.

  python gazebo_track/native_eval/make_uid_dataset.py                                   # -> data/objectnav_hm3d_v2_subset200_uid
  python gazebo_track/native_eval/make_uid_dataset.py --only 00800-TEEsavR23oF:3,9,10 \
         --out data/objectnav_hm3d_v2_smoke3_uid                                         # smoke subset
  python gazebo_track/native_eval/make_uid_dataset.py --filter data/objectnav_hm3d_v2_subset200_uid \
         --exclude-done logs/native/vlfm_r1 --out <dir>                                  # resume: episodes without a record
"""
import argparse, collections, glob, gzip, json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def done_keys(run_dir):
    """(scene, index) of the per-episode records already written by native_common.py"""
    out = set()
    for f in glob.glob(os.path.join(run_dir, "*", "ep_*.json")):
        m = re.match(r"ep_(\d+)_", os.path.basename(f))
        if m: out.add((os.path.basename(os.path.dirname(f)), int(m.group(1))))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--subset", default=f"{ROOT}/data/gazebo/subset200.json")
    ap.add_argument("--src", default=f"{ROOT}/data/objectnav_hm3d_v2/val")
    ap.add_argument("--out", default=f"{ROOT}/data/objectnav_hm3d_v2_subset200_uid")
    ap.add_argument("--only", default="", help="scene:i,j,...[;scene:...]  restrict to these subset episodes")
    ap.add_argument("--exclude-done", default="", help="run dir: leave out episodes that already have a record")
    ap.add_argument("--filter", default="", help="existing dataset made by this script: copy it minus --exclude-done episodes")
    a = ap.parse_args()
    if a.filter:   # resume mode: filter a dataset written by this script (episodes keep their info.subset_index)
        dk = done_keys(a.exclude_done) if a.exclude_done else set()
        os.makedirs(f"{a.out}/val/content", exist_ok=True)
        for f in glob.glob(f"{a.out}/val/content/*.json.gz"): os.remove(f)
        n = 0
        for f in sorted(glob.glob(f"{a.filter}/val/content/*.json.gz")):
            d = json.load(gzip.open(f))
            d["episodes"] = [e for e in d["episodes"]
                             if (e["scene_id"].split("/")[-2], int(e["info"]["subset_index"])) not in dk]
            if d["episodes"]:
                n += len(d["episodes"])
                with gzip.open(f"{a.out}/val/content/{os.path.basename(f)}", "wt") as g: json.dump(d, g)
        top = json.load(gzip.open(f"{a.filter}/val/val.json.gz"))
        with gzip.open(f"{a.out}/val/val.json.gz", "wt") as g: json.dump(top, g)
        print(f"{n} remaining episodes -> {a.out}/val/"); return
    sub = json.load(open(a.subset))
    want = collections.defaultdict(list)
    for e in sub["episodes"]: want[(e["scene_id"], e["key"])].append(e["index"])
    if a.only:
        keep = {}
        for part in a.only.split(";"):
            sc, idx = part.split(":"); keep[sc] = {int(i) for i in idx.split(",")}
        want = {k: [i for i in v if i in keep.get(k[0], ())] for k, v in want.items()}
    if a.exclude_done:
        dk = done_keys(a.exclude_done)
        want = {k: [i for i in v if (k[0], i) not in dk] for k, v in want.items()}
    want = {k: sorted(v) for k, v in want.items() if v}
    os.makedirs(f"{a.out}/val/content", exist_ok=True)
    for f in glob.glob(f"{a.out}/val/content/*.json.gz"): os.remove(f)
    n = 0
    for (scene, key), idxs in sorted(want.items()):
        d = json.load(gzip.open(f"{a.src}/content/{key}.json.gz"))
        eps = []
        for i in idxs:
            e = d["episodes"][i]
            e["info"] = dict(e.get("info") or {}, orig_episode_id=e["episode_id"], subset_index=i)
            e["episode_id"] = str(i)
            eps.append(e)
        d["episodes"] = eps; n += len(eps)
        with gzip.open(f"{a.out}/val/content/{key}.json.gz", "wt") as f: json.dump(d, f)
    top = json.load(gzip.open(f"{a.src}/val.json.gz")); top["episodes"] = []
    with gzip.open(f"{a.out}/val/val.json.gz", "wt") as f: json.dump(top, f)
    print(f"{n} episodes in {len(want)} scenes -> {a.out}/val/")


if __name__ == "__main__":
    main()
