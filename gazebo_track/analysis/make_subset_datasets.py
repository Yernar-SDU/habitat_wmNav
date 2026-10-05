#!/usr/bin/env python3
"""Write a filtered ObjectNav dataset containing only the frozen subset episodes, so ApexNav's habitat_evaluation.py (which
runs whole content files) evaluates exactly the subset. Episode order in each content file = subset order, so ApexNav's
record task No. n maps to the n-th subset episode of that scene (pair with analysis/pair.py --order ...).
   python gazebo_track/analysis/make_subset_datasets.py data/gazebo/subset200.json data/objectnav_hm3d_v2_subset200"""
import gzip, json, os, sys, collections
sub = json.load(open(sys.argv[1])); out_root = sys.argv[2]
src_root = "data/objectnav_hm3d_v2/val"
os.makedirs(f"{out_root}/val/content", exist_ok=True)
want = collections.defaultdict(set)
for e in sub["episodes"]: want[e["key"]].add(e["index"])
n = 0
for key, idxs in sorted(want.items()):
    d = json.load(gzip.open(f"{src_root}/content/{key}.json.gz"))
    d["episodes"] = [e for i, e in enumerate(d["episodes"]) if i in idxs]
    n += len(d["episodes"])
    with gzip.open(f"{out_root}/val/content/{key}.json.gz", "wt") as f: json.dump(d, f)
top = json.load(gzip.open(f"{src_root}/val.json.gz")); top["episodes"] = []
with gzip.open(f"{out_root}/val/val.json.gz", "wt") as f: json.dump(top, f)
print(f"{n} episodes in {len(want)} content files -> {out_root}/val/ (val.json.gz keeps the category mappings, no episodes)")
