#!/usr/bin/env python3
"""Per-episode table across several Gazebo run directories (repeats and/or variants of the same episodes).
   python3 gazebo_track/analysis/repeats.py logs/gz/c2_gt_00861 logs/gz/c2rep2_gt_00861 [more runs...] [--only 3,4,5]
Prints success/SPL/steps/contacts per run side by side, per-episode agreement, and mean SR/SPL per run over the common episodes."""
import argparse, glob, json, os, statistics as st, sys
sys.path.insert(0, os.path.dirname(__file__)); from aggregate import load, outcome

ap = argparse.ArgumentParser(); ap.add_argument("runs", nargs="+"); ap.add_argument("--only", help="comma-separated episode indices")
a = ap.parse_args(); only = {int(x) for x in a.only.split(",")} if a.only else None
runs = {}
for r in a.runs:
    recs = [x for x in load(r) if x["_valid"] and (only is None or x["index"] in only)]
    runs[r] = {x["index"]: x for x in recs}
common = sorted(set.intersection(*[set(v) for v in runs.values()])) if runs else []
names = [os.path.basename(r.rstrip("/")) for r in a.runs]
print("episodes common to all runs:", common)
print(f"{'idx':>3} {'cat':10s} " + " | ".join(f"{n[:26]:26s}" for n in names))
for i in common:
    cells = []
    for r in a.runs:
        x = runs[r][i]; cells.append(f"{'OK ' if x['success'] else 'no '} spl={x['spl']:.2f} n={x['steps']:3d} c={x['collisions']:3d} {outcome(x)[:6]}")
    cat = runs[a.runs[0]][i]["category"]
    print(f"{i:3d} {cat:10s} " + " | ".join(f"{c:26s}" for c in cells))
if common:
    print("\nover common episodes:")
    for r, n in zip(a.runs, names):
        xs = [runs[r][i] for i in common]
        print(f"  {n:34s} SR {100*st.mean(x['success'] for x in xs):5.1f}  SPL {100*st.mean(x['spl'] for x in xs):5.1f}  steps {st.mean(x['steps'] for x in xs):6.1f}  contacts {st.mean(x['collisions'] for x in xs):5.1f}")
    if len(a.runs) >= 2:
        agree = sum(len({runs[r][i]['success'] for r in a.runs}) == 1 for i in common)
        print(f"  outcome agreement across all runs: {agree}/{len(common)} episodes")
