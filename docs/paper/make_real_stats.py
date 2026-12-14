#!/usr/bin/env python3
"""Paired analysis of the real-robot check on the Unitree Go2, as pre-registered in docs/real_go2/PROTOCOL.md (section 9).

  python3 docs/paper/make_real_stats.py [run dir, default logs/real/go2] [--out docs/paper/tables]

Reads <dir>/R1/ep_*.json and <dir>/R2/ep_*.json (records of gazebo_track/objectnav_evaluator/run_real_episodes.py) and pairs
them by episode. Validity rule of the protocol: a run with three or more perception timeouts is invalid and is rerun once (the
operator first moves the invalid record into <condition>/invalid/); a pair that still contains an invalid run is excluded and
listed. Writes T_real.md (summary and per-episode table) and numbers_real.json to --out.

Primary:     success R1 - R2 in percentage points, with a paired 95 % bootstrap CI over episodes (2000 resamples, seed 0) and the
             exact two-sided McNemar test on the discordant pairs (the paper's functions, gazebo_track/analysis/paper_tables.py).
Secondary:   SPL, outcome classes (false-positive stops above all), steps, path length, blocked moves, perception wait, and
             success by run order (first or second run of a pair).
Manipulation check: R2 must deliver at least 3 detections per action (median over its runs); R1 delivers about 1.
Decision rule: supported = R1 above R2 in success and fewer false-positive stops in R1; partly supported = R1 above R2 in success
only; not supported = equal success; contradicted = R1 below R2; not informative = manipulation check failed. With about 20
pairs no plausible effect can reach significance (protocol section 9), so this is a check of direction; the CI is always reported.
"""
import argparse, glob, json, os, statistics as st, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "gazebo_track", "analysis"))
from paper_tables import boot_ci, mcnemar_p, hu, fmt_p   # noqa: E402  (the paper's statistics; the module chdirs to ROOT)

INVALID_TIMEOUTS = 3          # perception timeouts per run that make it invalid (network), fixed in the protocol
MIN_R2_DETECTIONS = 3.0       # manipulation check: median detections per action in R2
CLASSES = [("success", "success"), ("false_positive", "false-positive stop"), ("step_budget", "step budget exhausted"),
           ("intervention", "safety stop by the operator"), ("other", "other")]
COND = {"R1": "R1: one observation per action", "R2": "R2: 4 Hz stream"}


def load(d, cond):
    out = {}
    for f in sorted(glob.glob(os.path.join(d, cond, "ep_*.json"))):
        r = json.load(open(f)); r["_file"] = os.path.relpath(f, ROOT); out[r["episode_key"]] = r
    return out


def valid(r):
    return int(r.get("perc_timeouts", 0)) < INVALID_TIMEOUTS


def med(v):
    v = [x for x in v if x is not None]
    return st.median(v) if v else None


def mean(v):
    v = [x for x in v if x is not None]
    return st.mean(v) if v else None


def f1(x, sign=False):
    return "—" if x is None else hu(x, sign)


def f2(x):
    return "—" if x is None else f"{x:.2f}"


def run_perc_wait(r):
    return med([a[4] for a in r.get("actions", []) if a[0] != 0])   # action 0 = STOP: no perception wait


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("run_dir", nargs="?", default="logs/real/go2")
    ap.add_argument("--out", default="docs/paper/tables")
    a = ap.parse_args()
    d = a.run_dir if os.path.isabs(a.run_dir) else os.path.join(ROOT, a.run_dir)
    out_dir = a.out if os.path.isabs(a.out) else os.path.join(ROOT, a.out)
    R = {c: load(d, c) for c in COND}
    reruns = {c: len(glob.glob(os.path.join(d, c, "invalid", "ep_*.json"))) for c in COND}
    pairs, unpaired, invalid = [], [], []
    for k in sorted(set(R["R1"]) | set(R["R2"])):
        r1, r2 = R["R1"].get(k), R["R2"].get(k)
        if r1 is None or r2 is None:
            unpaired.append(k)
        elif not (valid(r1) and valid(r2)):
            invalid.append(k)
        else:
            pairs.append((k, r1, r2))
    n = len(pairs)
    if n == 0:
        raise SystemExit(f"no valid pairs in {d} (unpaired {len(unpaired)}, invalid {len(invalid)})")

    runs = {"R1": [p[1] for p in pairs], "R2": [p[2] for p in pairs]}
    s = {c: [int(bool(r["success"])) for r in runs[c]] for c in COND}
    diff = [x - y for x, y in zip(s["R1"], s["R2"])]
    b = sum(1 for x, y in zip(s["R1"], s["R2"]) if x and not y); c_ = sum(1 for x, y in zip(s["R1"], s["R2"]) if y and not x)
    p = mcnemar_p(b, c_); lo, hi = boot_ci(diff)
    cls = {c: {k: sum(1 for r in runs[c] if r["outcome"] == k) for k, _ in CLASSES} for c in COND}
    spl_pairs = [(r1["spl"], r2["spl"]) for _, r1, r2 in pairs if r1.get("spl") is not None and r2.get("spl") is not None]
    spl = {c: (mean([x[i] for x in spl_pairs]) if spl_pairs else None) for i, c in enumerate(COND)}
    spl_ci = boot_ci([x - y for x, y in spl_pairs]) if spl_pairs else (None, None)
    det = {c: med([r.get("perc_per_action") for r in runs[c]]) for c in COND}
    m = {c: dict(steps=med([r["steps"] for r in runs[c]]), path=med([r["path_length"] for r in runs[c]]),
                 blocked=mean([r["blocked_forward"] for r in runs[c]]), frames=med([r.get("frames_per_action") for r in runs[c]]),
                 wait=med([run_perc_wait(r) for r in runs[c]]),
                 backlog=sum(int((r.get("perc_results_drain") or {}).get("cld", 0)) for r in runs[c]),
                 minutes=med([r["wall_time"] / 60.0 for r in runs[c]]), emerg=sum(int(r.get("emergencies", 0)) for r in runs[c]))
         for c in COND}
    first = [r for _, r1, r2 in pairs for r in (r1, r2) if r.get("run_order") == 1]
    second = [r for _, r1, r2 in pairs for r in (r1, r2) if r.get("run_order") == 2]

    S1, S2 = sum(s["R1"]), sum(s["R2"]); fp1, fp2 = cls["R1"]["false_positive"], cls["R2"]["false_positive"]
    if det["R2"] is None or det["R2"] < MIN_R2_DETECTIONS:
        decision = (f"not informative: the manipulation check failed (R2 median detections per action {f1(det['R2'])}, "
                    f"required {MIN_R2_DETECTIONS:g})")
    elif S1 > S2:
        decision = ("supported (R1 above R2 in success, fewer false-positive stops in R1)" if fp1 < fp2 else
                    "partly supported (R1 above R2 in success, but not fewer false-positive stops)")
    elif S1 == S2:
        decision = "not supported (equal success in R1 and R2)"
    else:
        decision = "contradicted (R1 below R2 in success)"
    gz = None
    try:
        g = json.load(open(os.path.join(ROOT, "docs", "paper", "tables", "numbers_headline.json")))["steps"]["ps-C2"]
        gz = f"{hu(g['d'], True)} points [{hu(g['ci'][0], True)}, {hu(g['ci'][1], True)}]"
    except (OSError, KeyError, ValueError):
        pass

    pc = lambda k, c: hu(100.0 * cls[c][k] / n)
    L = ["# Real-robot check on a Unitree Go2: one observation per action (R1) against a 4 Hz stream (R2)", "",
         f"Generated by `docs/paper/make_real_stats.py` from `{os.path.relpath(d, ROOT)}` on {time.strftime('%Y-%m-%d %H:%M')}; "
         "protocol `docs/real_go2/PROTOCOL.md`.",
         f"Valid pairs: {n}. Excluded: {len(invalid)} pair(s) with an invalid run{(' (' + ', '.join(invalid) + ')') if invalid else ''}, "
         f"{len(unpaired)} unpaired run(s){(' (' + ', '.join(unpaired) + ')') if unpaired else ''}. "
         f"Reruns after an invalid run: R1 {reruns['R1']}, R2 {reruns['R2']}.", "",
         f"| Measure | {COND['R1']} | {COND['R2']} | R1 − R2 |", "|---|---|---|---|",
         f"| Success (%) | {hu(100.0 * S1 / n)} | {hu(100.0 * S2 / n)} | {hu(100.0 * st.mean(diff), True)} [{hu(100.0 * lo, True)}, "
         f"{hu(100.0 * hi, True)}]; McNemar p = {fmt_p(p)} ({b} vs {c_} discordant) |",
         f"| SPL (%) | {f1(None if spl['R1'] is None else 100 * spl['R1'])} | {f1(None if spl['R2'] is None else 100 * spl['R2'])} | "
         + (f"{hu(100 * (spl['R1'] - spl['R2']), True)} [{hu(100 * spl_ci[0], True)}, {hu(100 * spl_ci[1], True)}] |" if spl_pairs else "— |")]
    for k, label in CLASSES[1:]:
        L.append(f"| {label[0].upper() + label[1:]}, runs (%) | {cls['R1'][k]} ({pc(k, 'R1')}) | {cls['R2'][k]} ({pc(k, 'R2')}) | "
                 f"{cls['R1'][k] - cls['R2'][k]:+d} |")
    for key, label, fmt in [("steps", "Actions per run, median", f1), ("path", "Path length (m), median", f2),
                            ("blocked", "Blocked moves per run, mean", f1), ("frames", "Frames published per action, median", f1),
                            ("wait", "Perception wait after an action (s), median", f2),
                            ("backlog", "Detections arriving after the run (backlog), total", str),
                            ("minutes", "Run time (min), median", f1), ("emerg", "Emergency stops by the proximity ring", str)]:
        L.append(f"| {label} | {fmt(m['R1'][key])} | {fmt(m['R2'][key])} | |")
    L.append(f"| Detections per action, median (manipulation check: R2 at least {MIN_R2_DETECTIONS:g}) | {f1(det['R1'])} | {f1(det['R2'])} | |")
    L += ["", f"**Decision (pre-registered rule): {decision}.**"]
    if first and second:
        L.append(f"Run order: {hu(100.0 * st.mean(int(bool(r['success'])) for r in first))} % success in the first run of a pair, "
                 f"{hu(100.0 * st.mean(int(bool(r['success'])) for r in second))} % in the second.")
    if gz:
        L.append(f"Same contrast in Gazebo (C2-ps − C2, ApexNav, 200 episodes, three repeats each): {gz}.")
    L += ["", "## Per episode", "", "| Episode | Category | First | R1 outcome | R1 distance (m) | R2 outcome | R2 distance (m) |",
          "|---|---|---|---|---|---|---|"]
    dist = lambda r: "—" if r.get("final_distance_m") is None else f"{float(r['final_distance_m']):.1f}"
    for k, r1, r2 in pairs:
        fr = "R1" if r1.get("run_order") == 1 else ("R2" if r2.get("run_order") == 1 else "?")
        L.append(f"| {k} | {r1['category']} | {fr} | {r1['outcome']} | {dist(r1)} | {r2['outcome']} | {dist(r2)} |")
    os.makedirs(out_dir, exist_ok=True)
    open(os.path.join(out_dir, "T_real.md"), "w").write("\n".join(L) + "\n")
    num = dict(n_pairs=n, invalid=invalid, unpaired=unpaired, reruns=reruns, success={c: 100.0 * sum(s[c]) / n for c in COND},
               diff=100.0 * st.mean(diff), ci=[100.0 * lo, 100.0 * hi], mcnemar_p=p, discordant=[b, c_], classes=cls,
               spl={c: (None if spl[c] is None else 100.0 * spl[c]) for c in COND}, detections_per_action=det,
               secondary=m, decision=decision, source=os.path.relpath(d, ROOT))
    json.dump(num, open(os.path.join(out_dir, "numbers_real.json"), "w"), indent=1)
    print("\n".join(L))
    print(f"\nwrote {os.path.join(out_dir, 'T_real.md')} and numbers_real.json")


if __name__ == "__main__":
    main()
