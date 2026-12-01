#!/usr/bin/env python
"""Native habitat-lab evaluation of VLFM and ASCENT on the frozen 200-episode subset (journal review, 29 Nov 2026) vs the
Habitat ROS server (H-ROS) runs of the same agents.

Native runs: logs/native/<agent>_r<k>/<scene>/ep_*.json (gazebo_track/native_eval/, SETUP_NOTES 2026-11-29). Each record holds
the agent's own success / SPL (habitat-lab ObjectNav: STOP within 0.1 m geodesic of a goal view point, 500 steps), the stop
pose, the geodesic distance to the goal at the end (`distance_to_goal`), whether STOP was called, the path length and the
start geodesic, so success is recomputed here at 0.1 m (= native, a consistency check) and at 0.2 m (the benchmark's rule:
STOP within 0.2 m, as in H-ROS and Gazebo), with SPL@0.2 = S@0.2 * l / max(p, l) (habitat's SPL with the 0.2 m success).
H-ROS: logs/gz/vlfm_hab_r*, logs/gz/ascent_hab_r* through paper_tables.gazebo_run (valid records only; success at 0.2 m).

Per run: n, SR / SPL (native rule), SR@0.1 and SR@0.2 and SPL@0.2 from the stop distances, steps, collisions; mean ± sd over
the repeats. Paired with H-ROS on common episodes, per native repeat and pooled (per-episode mean over repeats):
ΔSR at 0.2 m (like for like) and at the native rule, 95 % bootstrap CI over episodes (2000 resamples, seed 0), exact McNemar
per repeat, ΔSPL@0.2 with Wilcoxon. Partial runs (< 200 records) are reported with their n and flagged.
   ~/miniconda3/envs/apexnav/bin/python docs/paper/summarise_native.py [--out docs/paper/tables/T_native.md] [--csv ...]
"""
import argparse, csv, glob, json, os, re, statistics as st, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); os.chdir(ROOT)
sys.path.insert(0, "gazebo_track/analysis")
from paper_tables import gazebo_run, load_gz, boot_ci, mcnemar_p, wilcoxon_p, fmt_p, hu  # noqa: E402

AGENTS = [("VLFM", "vlfm", "logs/gz/vlfm_hab_r*"), ("ASCENT", "ascent", "logs/gz/ascent_hab_r*")]


def pct(x): return hu(100 * x)
def ms(xs): return pct(st.mean(xs)) + (f" ± {pct(st.stdev(xs))}" if len(xs) > 1 else "")


def load_native(run_dir):
    rows = {}
    for f in sorted(glob.glob(os.path.join(run_dir, "*", "ep_*.json"))):
        r = json.load(open(f))
        dtg = float(r["distance_to_goal"]); stop = bool(r["stop_called"])
        l = float(r["geodesic_start"]); p = float(r["path_length"] or 0.0)
        s01, s02 = stop and dtg < 0.1, stop and dtg < 0.2
        rows[(r["scene"], int(r["index"]))] = dict(
            category=r["category"], success=bool(r["success"]), spl=float(r["spl"]), s01=s01, s02=s02,
            spl02=(l / max(p, l) if s02 and l > 0 else 0.0), dtg=dtg, stop=stop, steps=int(r["steps"]),
            collisions=r.get("collisions"), sd=r.get("native_success_distance"), wall=r.get("wall_time"))
    return rows


def hros_runs(pattern):
    """H-ROS runs: paper_tables.gazebo_run rows plus the raw stop flag (records validated by aggregate.valid)"""
    out = []
    for d in sorted(x for x in glob.glob(pattern) if os.path.isdir(x) and "smoke" not in x):
        rows = gazebo_run(d)
        stop = {(r["_scene"], int(r["index"])): bool(r["stopped"]) for r in load_gz(d)}
        for k, v in rows.items():
            v["stop"] = stop.get(k, False); v["s01"] = v["stop"] and v["dtg"] < 0.1; v["s02"] = v["success"]
        out.append((os.path.basename(d), rows))
    return out


def run_row(name, rows, n_full=200):
    v = list(rows.values()); f = lambda key: st.mean(1.0 if x[key] else 0.0 for x in v)
    flag = "" if len(v) >= n_full else " (partial)"
    return [name + flag, str(len(v)), pct(f("success")), pct(st.mean(x["spl"] for x in v)), pct(f("s01")), pct(f("s02")),
            pct(st.mean(x["spl02"] for x in v)), f"{st.mean(x['steps'] for x in v):.0f}",
            f"{st.mean(x['collisions'] for x in v if x['collisions'] is not None):.1f}"]


def paired(nat, hros, key_nat, key_h):
    """paired success difference native - H-ROS on common episodes; nat may be a list of runs (pooled per-episode mean)"""
    nats = nat if isinstance(nat, list) else [nat]
    keys = sorted(set(hros).intersection(*[set(r) for r in nats]))
    d = [st.mean(1.0 if r[k][key_nat] else 0.0 for r in nats) - (1.0 if hros[k][key_h] else 0.0) for k in keys]
    lo, hi = boot_ci(d)
    out = dict(n=len(keys), dsr=st.mean(d) if d else float("nan"), lo=lo, hi=hi, p=float("nan"))
    if len(nats) == 1:
        b = sum(1 for k in keys if nats[0][k][key_nat] and not hros[k][key_h])
        c = sum(1 for k in keys if hros[k][key_h] and not nats[0][k][key_nat])
        out.update(p=mcnemar_p(b, c), only_native=b, only_hros=c)
    return out, keys


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--native-root", default="logs/native")
    ap.add_argument("--out", default="", help="also write the Markdown here")
    ap.add_argument("--csv", default="", help="per-episode paired rows (native runs and H-ROS)")
    a = ap.parse_args()
    md, csv_rows = [], []
    md.append("# Native habitat-lab evaluation vs Habitat ROS server (H-ROS), 200-episode subset\n")
    md.append("SR / SPL: the agent's own rule (habitat-lab ObjectNav, STOP within 0.1 m). SR@0.1, SR@0.2, SPL@0.2: recomputed from "
              "the geodesic distance at the stop (STOP called and distance < threshold). H-ROS success is at 0.2 m. "
              "Percent; mean ± sd over repeats.\n")
    for label, agent, hpat in AGENTS:
        runs = []
        for d in sorted(glob.glob(os.path.join(a.native_root, f"{agent}_r*"))):
            if os.path.isdir(d) and re.fullmatch(rf"{agent}_r\d+", os.path.basename(d)):
                rows = load_native(d)
                if rows: runs.append((os.path.basename(d), rows))
        hr = hros_runs(hpat)
        md.append(f"\n## {label}\n")
        head = ["run", "n", "SR (native)", "SPL (native)", "SR@0.1", "SR@0.2", "SPL@0.2", "steps", "collisions"]
        tab = [head, ["---"] * len(head)]
        for name, rows in runs: tab.append(run_row(name, rows))
        if len(runs) > 1:
            m = lambda key: [st.mean(1.0 if x[key] else 0.0 for x in r.values()) for _, r in runs]
            mspl = lambda key: [st.mean(x[key] for x in r.values()) for _, r in runs]
            tab.append(["native mean ± sd", "/".join(str(len(r)) for _, r in runs), ms(m("success")), ms(mspl("spl")), ms(m("s01")),
                        ms(m("s02")), ms(mspl("spl02")), "", ""])
        for name, rows in hr:
            v = list(rows.values())
            tab.append([f"H-ROS {name}", str(len(v)), "—", "—", pct(st.mean(1.0 if x["s01"] else 0.0 for x in v)),
                        pct(st.mean(1.0 if x["s02"] else 0.0 for x in v)), pct(st.mean(x["spl"] for x in v)),
                        f"{st.mean(x['steps'] for x in v):.0f}", f"{st.mean(x['collisions'] for x in v):.1f}"])
        md += ["| " + " | ".join(r) + " |" for r in tab]
        if not runs:
            md.append("\nno native runs yet\n"); continue
        # consistency: the native success must equal STOP within the native success distance
        for name, rows in runs:
            bad = [k for k, x in rows.items() if x["success"] != (x["stop"] and x["dtg"] < (x["sd"] or 0.1))]
            if bad: md.append(f"\nWARNING {name}: native success differs from the recomputed one on {len(bad)} episodes: {bad[:5]}")
        if not hr:
            md.append("\nno H-ROS run found\n"); continue
        md.append(f"\nPaired with H-ROS ({', '.join(n for n, _ in hr)}; common episodes), native − H-ROS, percentage points:\n")
        ptab = [["native", "n", "ΔSR@0.2 [95 % CI]", "only native / only H-ROS @0.2", "McNemar p", "ΔSR@0.1 [95 % CI]",
                 "ΔSPL@0.2", "Wilcoxon p"], ["---"] * 8]
        for hname, hrows in hr:
            for name, rows in runs + ([("pooled", [r for _, r in runs])] if len(runs) > 1 else []):
                p2, keys = paired(rows, hrows, "s02", "s02"); p1, _ = paired(rows, hrows, "s01", "s01")
                nats = rows if isinstance(rows, list) else [rows]
                xs = [st.mean(r[k]["spl02"] for r in nats) for k in keys]; ys = [hrows[k]["spl"] for k in keys]
                dspl = st.mean(x - y for x, y in zip(xs, ys)) if keys else float("nan")
                ptab.append([f"{name} vs {hname}", str(p2["n"]), f"{hu(100 * p2['dsr'], True)} [{hu(100 * p2['lo'], True)}, {hu(100 * p2['hi'], True)}]",
                             f"{p2.get('only_native', '—')} / {p2.get('only_hros', '—')}", fmt_p(p2["p"]),
                             f"{hu(100 * p1['dsr'], True)} [{hu(100 * p1['lo'], True)}, {hu(100 * p1['hi'], True)}]",
                             hu(100 * dspl, True), fmt_p(wilcoxon_p(xs, ys))])
        md += ["| " + " | ".join(r) + " |" for r in ptab]
        # stop-distance profile: how many native failures are STOPs between 0.1 and 0.2 m
        for name, rows in runs:
            near = sum(1 for x in rows.values() if x["stop"] and 0.1 <= x["dtg"] < 0.2)
            md.append(f"\n{name}: {near} STOPs at 0.1–0.2 m (failures natively, successes at 0.2 m); "
                      f"{sum(1 for x in rows.values() if not x['stop'])} episodes without STOP (step budget).")
        for name, rows in runs:
            for k, x in sorted(rows.items()):
                h = hr[0][1].get(k)
                csv_rows.append(dict(agent=agent, run=name, scene=k[0], index=k[1], category=x["category"], success_native=int(x["success"]),
                                     spl_native=round(x["spl"], 4), dtg=round(x["dtg"], 4), stop=int(x["stop"]), s01=int(x["s01"]),
                                     s02=int(x["s02"]), spl02=round(x["spl02"], 4), steps=x["steps"],
                                     hros_run=hr[0][0], hros_success=(int(h["success"]) if h else ""), hros_spl=(round(h["spl"], 4) if h else ""),
                                     hros_dtg=(round(h["dtg"], 4) if h else ""), hros_steps=(h["steps"] if h else "")))
    text = "\n".join(md) + "\n"
    print(text)
    if a.out:
        os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True); open(a.out, "w").write(text)
    if a.csv and csv_rows:
        with open(a.csv, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(csv_rows[0])); w.writeheader(); w.writerows(csv_rows)


if __name__ == "__main__":
    main()
