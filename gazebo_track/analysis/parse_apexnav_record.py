#!/usr/bin/env python3
"""Parse ApexNav's record.txt (per-episode blocks with *running-average* metrics) into per-episode rows.
   python gazebo_track/analysis/parse_apexnav_record.py <record.txt> [--json out.json]
Per-episode SPL / SoftSPL / DTG are recovered from consecutive running averages: x_n = n*avg_n - (n-1)*avg_{n-1}."""
import argparse, json, re

LABEL2CAT = {"couch": "sofa", "tv": "tv_monitor", "potted plant": "plant", "chair": "chair", "bed": "bed", "toilet": "toilet"}

def parse(path):
    txt = open(path).read()
    blocks = [b for b in txt.split("Scene ID:") if "Episode ID" in b]
    rows = []
    for b in blocks:
        g = lambda pat, cast=float: cast(re.search(pat, b).group(1)) if re.search(pat, b) else None
        rows.append(dict(task_no=g(r"No\.(\d+) task", int), episode_id=g(r"Episode ID: (\S+)", str), label=g(r"target to find is (.+)", str).strip(),
                         result=g(r"success or not: (.+)", str).strip(), avg_sr=g(r"Average Success\s*\|\s*([\d.]+)%"), avg_spl=g(r"Average SPL\s*\|\s*([\d.]+)%"),
                         avg_soft=g(r"Average Soft SPL\s*\|\s*([\d.]+)%"), avg_dtg=g(r"Distance to Goal\s*\|\s*([\d.]+)"), time_s=g(r"([\d.]+) seconds spend")))
    rows.sort(key=lambda r: r["task_no"])
    prev = dict(avg_sr=0.0, avg_spl=0.0, avg_soft=0.0, avg_dtg=0.0)
    for i, r in enumerate(rows, 1):
        for k, out in [("avg_sr", "success"), ("avg_spl", "spl"), ("avg_soft", "soft_spl"), ("avg_dtg", "distance_to_goal")]:
            v = i * r[k] - (i - 1) * prev[k]
            r[out] = (v / 100.0) if k != "avg_dtg" else v
        r["success"] = bool(round(r["success"]))
        r["category"] = LABEL2CAT.get(r["label"], r["label"])
        prev = {k: r[k] for k in prev}
    return rows

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("record"); ap.add_argument("--json"); a = ap.parse_args()
    rows = parse(a.record)
    n = len(rows); print(f"{a.record}: {n} episodes | SR {100*sum(r['success'] for r in rows)/n:.1f}% SPL {100*sum(r['spl'] for r in rows)/n:.1f}% SoftSPL {100*sum(r['soft_spl'] for r in rows)/n:.1f}% DTG {sum(r['distance_to_goal'] for r in rows)/n:.2f} | mean time {sum(r['time_s'] for r in rows)/n:.0f}s")
    for r in rows: print(f"  #{r['task_no']:2d} id {r['episode_id']:>2} {r['category']:10s} {r['result']:28s} spl={r['spl']:.3f} dtg={r['distance_to_goal']:.2f} t={r['time_s']:.0f}s")
    if a.json: json.dump(rows, open(a.json, "w"), indent=1); print("->", a.json)
