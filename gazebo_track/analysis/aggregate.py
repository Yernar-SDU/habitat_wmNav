#!/usr/bin/env python3
"""Aggregate per-episode JSON records written by objectnav_evaluator (Gazebo) into SR / SPL / SoftSPL / DTG / steps / collisions.
   python gazebo_track/analysis/aggregate.py logs/gz/<run>            (recurses over scenes)
   python gazebo_track/analysis/aggregate.py logs/gz/<run> --csv out.csv"""
import argparse, glob, json, os, statistics as st

def frame_distinct_ratio(f, r):
    """Fraction of distinct saved RGB frames (frames_<key>/step_*.png) — 1.0 in a healthy run; ~0 when the bridge's RGB feed froze."""
    import hashlib
    d = os.path.join(os.path.dirname(f), "frames_" + r["episode_key"])
    if not os.path.isdir(d): return None
    hs = [hashlib.md5(open(os.path.join(d, x), "rb").read()).hexdigest() for x in os.listdir(d) if x.endswith(".png")]
    return (len(set(hs)) / len(hs)) if len(hs) >= 5 else None

def perc_stalls(r, grace=10):
    """Steps (after the first `grace` steps) whose perception sync waited >= 14.9 s (the 15 s cap): the perception node produced
    nothing for that step. The first steps of a slot run can legitimately wait while two freshly started perception nodes
    warm up against the shared servers (seen 2026-09-15: 4 × 15 s at steps 0–3 and again at steps 4–7, then normal) — not a stall."""
    return sum(1 for i, x in enumerate(r.get("actions", [])) if i >= grace and len(x) > 4 and x[4] >= 14.9)

def valid(r):
    """Stale-RGB check (incident 2026-09-15): distinct RGB frames must scale with the number of steps that moved the camera.
    Perception-stall check (2026-09-16): >= 3 steps at the 15 s sync cap -> the episode was planned on stale detections.
    Physics-fault check (2026-10-05, wheeled robot): the evaluator flags a body that left the floor."""
    if perc_stalls(r) >= 3:
        return False
    if r.get("physics_fault"):   # wheeled body left the floor (dartsim divergence): infrastructure fault, rerun the episode
        return False
    if r.get("rgb_frames") is not None:   # count only steps that moved the camera: a refused action (wheeled robot's cliff / turn guard,
        # blocked forward) legitimately repeats the view; 00843 ep 19 (C4-ps r2) had 276 refused actions and was flagged stale
        acts = r.get("actions") or []
        moved = sum(1 for x in acts if len(x) > 1 and abs(x[1]) > 0.01) if acts else r["steps"]
        return not (moved >= 20 and r.get("rgb_distinct", 0) < 0.3 * moved)
    fr = r.get("_frame_distinct")
    return fr is None or fr >= 0.5

def load(run_dir, check_frames=True):
    recs = []
    for f in sorted(glob.glob(os.path.join(run_dir, "**", "ep_*.json"), recursive=True)):
        if os.sep + "invalid" in f: continue
        r = json.load(open(f)); r["_file"] = f; r["_scene"] = os.path.basename(os.path.dirname(f))
        r["_frame_distinct"] = frame_distinct_ratio(f, r) if check_frames else None
        r["_valid"] = valid(r); recs.append(r)
    return recs

def outcome(r, max_steps=500):
    """success | false_stop (STOP far from goal) | timeout (step budget) | aborted (planner gave up / no action)."""
    if r["success"]: return "success"
    if r["stopped"]: return "false_stop"
    if r["steps"] >= max_steps: return "timeout"
    return "aborted"

def summarize(recs):
    n = len(recs)
    if not n: return {}
    sr = 100 * sum(r["success"] for r in recs) / n
    spl = 100 * sum(r["spl"] for r in recs) / n
    soft = 100 * sum(r["soft_spl"] for r in recs) / n
    dtg = st.mean(min(r["distance_to_goal"], 99) for r in recs)
    outs = [outcome(r) for r in recs]
    return dict(n=n, SR=round(sr, 1), SPL=round(spl, 1), SoftSPL=round(soft, 1), DTG=round(dtg, 2),
                outcomes={k: outs.count(k) for k in ("success", "false_stop", "timeout", "aborted") if outs.count(k)},
                blocked=round(st.mean(r.get("blocked_forward", 0) for r in recs), 1),
                steps=round(st.mean(r["steps"] for r in recs), 1), path_m=round(st.mean(r["path_length"] for r in recs), 1),
                collisions=round(st.mean(r["collisions"] for r in recs), 2), stopped=round(100 * sum(r["stopped"] for r in recs) / n, 1),
                wall_s=round(st.mean(r["wall_time"] for r in recs), 0),
                perc_timeouts=sum(sum(1 for x in r.get("actions", []) if x[4] >= 2.95) for r in recs))   # steps that hit the perception sync timeout (3 s runs) / >=2.95 s waits

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("run_dir"); ap.add_argument("--csv"); a = ap.parse_args()
    recs = load(a.run_dir)
    bad = [r for r in recs if not r["_valid"]]
    print(f"{a.run_dir}: {len(recs)} episodes" + (f"  ({len(bad)} INVALID (stale RGB or perception stall): {[r['episode_key'] for r in bad]}; excluded)" if bad else ""))
    recs = [r for r in recs if r["_valid"]]
    print("ALL      ", summarize(recs))
    for cat in sorted({r["category"] for r in recs}):
        print(f"{cat:9s}", summarize([r for r in recs if r["category"] == cat]))
    for sc in sorted({r["_scene"] for r in recs}):
        print(f"scene {sc}", summarize([r for r in recs if r["_scene"] == sc]))
    if a.csv:
        import csv
        keys = ["_scene", "episode_key", "category", "success", "spl", "soft_spl", "distance_to_goal", "steps", "path_length", "collisions", "stopped", "wall_time"]
        with open(a.csv, "w", newline="") as f:
            w = csv.writer(f); w.writerow(keys); [w.writerow([r.get(k) for k in keys]) for r in recs]
        print("csv ->", a.csv)
