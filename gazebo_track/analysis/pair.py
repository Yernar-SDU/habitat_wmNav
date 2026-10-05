#!/usr/bin/env python3
"""Pair Habitat (ApexNav record.txt) and Gazebo (objectnav_evaluator ep_*.json) results episode by episode.
   python gazebo_track/analysis/pair.py <habitat record.txt> <gazebo run dir> [--json out.json]
Episodes are matched on (episode_id, category); prints SR/SPL per condition, agreement, McNemar discordant counts."""
import argparse, glob, json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from parse_apexnav_record import parse

def gz_rows(run_dir):
    rows = []
    for f in glob.glob(os.path.join(run_dir, "**", "ep_*.json"), recursive=True):
        if os.sep + "invalid" in f: continue          # quarantined records (stale-RGB incident 2026-09-15)
        r = json.load(open(f)); rows.append(r)
    return rows

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("record"); ap.add_argument("gz_dir"); ap.add_argument("--order", help="<key>.habitat_order.json"); ap.add_argument("--json"); a = ap.parse_args()
    # ApexNav's record numbers episodes sequentially (task_no) in habitat-lab's iteration order; map task_no -> dataset index
    # via <key>.habitat_order.json (analysis/habitat_order.py) when present, else assume file order (task_no - 1).
    order_file = a.order or ""
    t2i = {o["task_no"]: o["index"] for o in json.load(open(order_file))} if order_file and os.path.exists(order_file) else None
    hab = {}
    for r in parse(a.record):
        idx = t2i[r["task_no"]] if t2i else r["task_no"] - 1
        hab[(idx, r["category"])] = r
    gz = {(int(r["index"]), r["category"]): r for r in gz_rows(a.gz_dir)}
    keys = sorted(set(hab) & set(gz))
    print(f"habitat episodes {len(hab)}, gazebo episodes {len(gz)}, paired {len(keys)}")
    if not keys: sys.exit(0)
    hs = [hab[k]["success"] for k in keys]; gs = [gz[k]["success"] for k in keys]
    b = sum(1 for h, g in zip(hs, gs) if h and not g); c = sum(1 for h, g in zip(hs, gs) if g and not h)
    print(f"SR  habitat {100*sum(hs)/len(keys):.1f}%  gazebo {100*sum(gs)/len(keys):.1f}%  | agree {100*sum(h==g for h,g in zip(hs,gs))/len(keys):.0f}% | habitat-only successes {b}, gazebo-only {c} (McNemar discordant pairs)")
    print(f"SPL habitat {100*sum(hab[k]['spl'] for k in keys)/len(keys):.1f}%  gazebo {100*sum(gz[k]['spl'] for k in keys)/len(keys):.1f}%")
    print(f"{'idx':>4} {'category':10s} {'hab':>5} {'gz':>5} {'hab_spl':>8} {'gz_spl':>7} {'gz_steps':>8} {'gz_coll':>7} {'gz_dtg':>7}")
    rows = []
    for k in keys:
        h, g = hab[k], gz[k]
        print(f"{k[0]:>4} {k[1]:10s} {str(h['success']):>5} {str(g['success']):>5} {h['spl']:8.3f} {g['spl']:7.3f} {g['steps']:8d} {g['collisions']:7d} {g['distance_to_goal']:7.2f}")
        rows.append(dict(index=k[0], category=k[1], habitat=h, gazebo={kk: g[kk] for kk in ["success", "spl", "soft_spl", "distance_to_goal", "steps", "collisions", "path_length", "wall_time", "stopped"]}))
    if a.json: json.dump(rows, open(a.json, "w"), indent=1); print("->", a.json)
