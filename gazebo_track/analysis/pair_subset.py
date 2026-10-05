#!/usr/bin/env python3
"""Pair a multi-scene ApexNav Habitat record.txt (e.g. videos/c0_subset200/record.txt) with a Gazebo subset run directory.
   python3 gazebo_track/analysis/pair_subset.py <record.txt> <gz_run_dir> [--subset data/gazebo/subset200.json] [--csv out.csv]
Habitat episodes are identified by (scene, episode_id, category) and mapped to the Gazebo (scene, index) through the frozen
subset file (duplicate ids within a scene are assigned in order of appearance). Prints SR/SPL for both, agreement, McNemar
discordant counts, per-category rows; excludes Gazebo records that fail the validity filter."""
import argparse, json, os, re, statistics as st, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from aggregate import load
from parse_apexnav_record import parse

def hab_rows(record):
    rows = parse(record)
    txt = open(record).read(); blocks = [b for b in txt.split("Scene ID:") if "Episode ID" in b]
    scenes = {}
    for b in blocks:
        m = re.search(r"val/(\d{5}-\w+)/", b); t = re.search(r"No\.(\d+) task", b)
        if m and t: scenes[int(t.group(1))] = m.group(1)
    for r in rows: r["scene_id"] = scenes.get(r["task_no"])
    return rows

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("record"); ap.add_argument("gz_dir"); ap.add_argument("--subset", default="data/gazebo/subset200.json"); ap.add_argument("--csv")
    a = ap.parse_args()
    # make_subset_datasets.py renumbers episode ids 0..n-1 per scene in the order of the subset's episode list, so the Habitat
    # episode_id is the position within that scene's list; categories are cross-checked.
    sub = json.load(open(a.subset)); per_scene = {}
    for e in sub["episodes"]:
        per_scene.setdefault(e["scene_id"], []).append(e)
    hab = hab_rows(a.record); mism = 0
    for r in hab:
        lst = per_scene.get(r["scene_id"], []); k = int(r["episode_id"]) if str(r["episode_id"]).isdigit() else -1
        if 0 <= k < len(lst):
            r["index"] = int(lst[k]["index"])
            if lst[k]["category"] != r["category"]: mism += 1
        else:
            r["index"] = None
    if mism: print(f"WARNING: {mism} category mismatches between record and subset (check episode numbering)")
    gz = {(r["_scene"], int(r["index"])): r for r in load(a.gz_dir) if r["_valid"]}
    pairs = [(h, gz[(h["scene_id"], h["index"])]) for h in hab if h["index"] is not None and (h["scene_id"], h["index"]) in gz]
    unmatched = sum(1 for h in hab if h["index"] is None)
    print(f"habitat episodes {len(hab)} (unmatched to subset: {unmatched}), gazebo valid {len(gz)}, paired {len(pairs)}")
    if not pairs: return
    hs = [h["success"] for h, g in pairs]; gs = [g["success"] for h, g in pairs]
    print(f"SR  habitat {100*st.mean(hs):.1f}%  gazebo {100*st.mean(gs):.1f}%  | agree {100*st.mean(x == y for x, y in zip(hs, gs)):.0f}% | "
          f"habitat-only {sum(x and not y for x, y in zip(hs, gs))}, gazebo-only {sum(y and not x for x, y in zip(hs, gs))}")
    print(f"SPL habitat {100*st.mean(h['spl'] for h, g in pairs):.1f}%  gazebo {100*st.mean(g['spl'] for h, g in pairs):.1f}%")
    print(f"{'category':10s} {'n':>3} {'SR hab':>7} {'SR gz':>6} {'SPL hab':>8} {'SPL gz':>7}")
    for cat in sorted({h["category"] for h, g in pairs}):
        p = [(h, g) for h, g in pairs if h["category"] == cat]
        print(f"{cat:10s} {len(p):3d} {100*st.mean(h['success'] for h,g in p):7.1f} {100*st.mean(g['success'] for h,g in p):6.1f} {100*st.mean(h['spl'] for h,g in p):8.1f} {100*st.mean(g['spl'] for h,g in p):7.1f}")
    if a.csv:
        import csv
        with open(a.csv, "w", newline="") as f:
            w = csv.writer(f); w.writerow(["scene", "index", "episode_id", "category", "hab_success", "hab_spl", "gz_success", "gz_spl", "gz_steps", "gz_collisions", "gz_floor_dz_max"])
            for h, g in pairs: w.writerow([h["scene_id"], h["index"], h["episode_id"], h["category"], h["success"], round(h["spl"], 3), g["success"], round(g["spl"], 3), g["steps"], g["collisions"], g.get("floor_dz_max")])
        print("csv ->", a.csv)

if __name__ == "__main__":
    main()
