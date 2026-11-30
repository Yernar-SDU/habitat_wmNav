#!/usr/bin/env python
"""Scene-clustered statistics for the frozen-subset contrasts (journal revision, 26 Nov 2026).

Answers reviewer points M1 and M6: episodes are nested in scenes (3-8 per scene), so the confidence intervals resample
scenes, not episodes; each contrast gets one pooled test over all repeats (a scene-level sign-flip permutation test on the
repeat-averaged per-episode success difference) instead of one McNemar test per repeat; the family of contrasts is
Holm-adjusted; every contrast is reported with the largest loss its interval still allows.

   ~/miniconda3/envs/apexnav/bin/python docs/paper/make_clustered_stats.py
Writes docs/paper/tables/numbers_clustered.json and docs/paper/tables/T_clustered.md.
"""
import glob, json, os, random, statistics as st, sys
from collections import defaultdict
from decimal import Decimal, ROUND_HALF_UP

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); os.chdir(ROOT)
sys.path.insert(0, "gazebo_track/analysis"); from paper_tables import habitat_subset, gazebo_run, APEX

sub = json.load(open("data/gazebo/subset200.json"))
ref = habitat_subset(f"{APEX}/c0_subset200/record.txt", sub)
hab_rep = [habitat_subset(f, sub) for f in sorted(glob.glob(f"{APEX}/c0_subset200_rep*/record.txt"))]
def gz(pattern): return [r for r in (gazebo_run(d) for d in sorted(glob.glob(pattern)) if os.path.isdir(d)) if len(r) >= 200]
RUNS = {
    "C0": [ref], "C0rep": hab_rep, "C0both": [ref] + hab_rep,
    "hros": gz("logs/gz/hab_apexnav_srv_r*"), "hsync": gz("logs/gz/hab_apexnav_srv_syncall_r*"),
    "abort": gz("logs/gz/c2c_subset200_r*"), "C2": gz("logs/gz/c2p_subset200_r*"), "exp": gz("logs/gz/c2g_subset200_r*"),
    "hr": gz("logs/gz/c2h_subset200_r*"), "ps": gz("logs/gz/c2s_subset200_r*"), "ysync": gz("logs/gz/c2y_subset200_r*"),
    "C3": gz("logs/gz/c3p_subset200_r1"),
    # journal review (29-30 Nov 2026): the missing 2x2 cell and the body-radius sensitivity
    "abort_ps": gz("logs/gz/c2cs_subset200_r*"), "ps_r23": gz("logs/gz/c2s_r23c10_subset200_r*"),
}
keys = sorted(ref)   # (scene_id, episode_index)
for c, runs in RUNS.items(): assert runs and all(all(k in r for k in keys) for r in runs), c
scenes = sorted({k[0] for k in keys})
by_scene = defaultdict(list)
for i, k in enumerate(keys): by_scene[k[0]].append(i)

def ep(runs): return [st.mean(float(r[k]["success"]) for r in runs) for k in keys]
def r1(x): return float(Decimal(str(x)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))

def clustered_ci(d, n=4000, seed=0):
    rng = random.Random(seed); S = len(scenes); out = []
    for _ in range(n):
        idx = [i for _ in range(S) for i in by_scene[scenes[rng.randrange(S)]]]
        out.append(sum(d[i] for i in idx) / len(idx))
    out.sort(); return out[int(0.025 * n)], out[int(0.975 * n) - 1]

def episode_ci(d, n=4000, seed=0):
    rng = random.Random(seed); m = len(d)
    out = sorted(sum(d[rng.randrange(m)] for _ in range(m)) / m for _ in range(n)); return out[int(0.025 * n)], out[int(0.975 * n) - 1]

def signflip_p(d, n=20000, seed=1):
    """Two-sided scene-level sign-flip permutation test of mean(d) = 0 (scene totals exchangeable in sign under H0)."""
    rng = random.Random(seed); tot = [sum(d[i] for i in by_scene[s]) for s in scenes]; obs = abs(sum(tot))
    hits = sum(abs(sum(t if rng.random() < 0.5 else -t for t in tot)) >= obs - 1e-12 for _ in range(n))
    return (hits + 1) / (n + 1)

CONTRASTS = [  # (name, test, reference, family); family 'main' is Holm-adjusted together
    ("naive port: contact-abort vs C0", "abort", "C0", "main"),
    ("executor: C2 vs contact-abort", "C2", "abort", "main"),
    ("cadence: C2-ps vs C2", "ps", "C2", "main"),
    ("residual: C2-ps vs C0", "ps", "C0", "main"),
    ("front end in Habitat: H-ROS vs C0", "hros", "C0", "main"),
    ("sync release in Habitat: H-ROS-sync vs H-ROS", "hsync", "hros", "main"),
    ("H-ROS-sync vs C0", "hsync", "C0", "main"),
    ("same front end, first-message release: C2-ps vs H-ROS", "ps", "hros", "main"),
    ("same front end, synchronous release: C2-ps-sync vs H-ROS-sync", "ysync", "hsync", "main"),
    ("sync release in Gazebo: C2-ps-sync vs C2-ps", "ysync", "ps", "main"),
    ("C2-ps-sync vs C0", "ysync", "C0", "main"),
    ("exposure match: C2+exp vs C2", "exp", "C2", "main"),
    ("Habitat renderer: C2-hr vs C2", "hr", "C2", "main"),
    ("estimated pose: C3 vs C2", "C3", "C2", "main"),
    ("C2 vs C0", "C2", "C0", "main"),
    ("cadence under contact-abort: contact-abort-ps vs contact-abort", "abort_ps", "abort", "main"),
    ("executor under one observation per action: C2-ps vs contact-abort-ps", "ps", "abort_ps", "main"),
    ("contact-abort-ps vs C0", "abort_ps", "C0", "main"),
    ("radius 0.23 m: C2-ps-r23 vs C2-ps", "ps_r23", "ps", "main"),
    ("C2-ps-r23 vs C0", "ps_r23", "C0", "main"),
    ("interaction executor x cadence", ("ps", "abort_ps", "C2", "abort"), None, "main"),
    ("sensitivity: C2-ps vs mean of both C0 runs", "ps", "C0both", "sens"),
    ("sensitivity: contact-abort vs mean of both C0 runs", "abort", "C0both", "sens"),
    ("sensitivity: C2-ps-sync vs mean of both C0 runs", "ysync", "C0both", "sens"),
]
res = []
for name, a, b, fam in CONTRASTS:
    if isinstance(a, tuple):   # difference of differences (a0 - a1) - (a2 - a3) per episode: 2x2 interaction
        e = [ep(RUNS[c]) for c in a]; d = [(w - x) - (y - z) for w, x, y, z in zip(*e)]
        k_t, k_r, a, b = min(len(RUNS[a[0]]), len(RUNS[a[1]])), min(len(RUNS[a[2]]), len(RUNS[a[3]])), "+".join(a), "2x2"
    else:
        ga, gb = ep(RUNS[a]), ep(RUNS[b]); d = [x - y for x, y in zip(ga, gb)]; k_t, k_r = len(RUNS[a]), len(RUNS[b])
    lo, hi = clustered_ci(d); elo, ehi = episode_ci(d)
    res.append(dict(name=name, test=a, ref=b, family=fam, dSR=100 * st.mean(d), ci_scene=[100 * lo, 100 * hi],
                    ci_episode=[100 * elo, 100 * ehi], p=signflip_p(d), k_test=k_t, k_ref=k_r))
main = sorted([r for r in res if r["family"] == "main"], key=lambda r: r["p"]); m = len(main); run = 0.0
for i, r in enumerate(main):
    run = max(run, min(1.0, (m - i) * r["p"])); r["p_holm"] = run
for r in res:
    r.setdefault("p_holm", None)
    lo, hi = r["ci_scene"]; r["largest_loss_allowed"] = -lo if lo < 0 else 0.0; r["largest_gain_allowed"] = hi if hi > 0 else 0.0

def agree(r, s): return 100 * st.mean(r[k]["success"] == s[k]["success"] for k in keys)
extra = dict(hros_self_agreement=agree(*RUNS["hros"][:2]) if len(RUNS["hros"]) >= 2 else None,
             hsync_self_agreement=agree(*RUNS["hsync"][:2]) if len(RUNS["hsync"]) >= 2 else None,
             c0_self_agreement=agree(ref, hab_rep[0]) if hab_rep else None,
             c2_pairwise_agreement=[agree(RUNS["C2"][i], RUNS["C2"][j]) for i in range(3) for j in range(i + 1, 3)],
             n_scenes=len(scenes), episodes_per_scene=[len(by_scene[s]) for s in scenes])
json.dump(dict(contrasts=res, extra=extra), open("docs/paper/tables/numbers_clustered.json", "w"), indent=1)

f = lambda x: f"{r1(x):+.1f}"
md = ["# Scene-clustered contrasts (200 episodes, 36 scenes)", "",
      "ΔSR in points on repeat-averaged per-episode success; 95 % CI from a scene-level cluster bootstrap (4000 resamples); "
      "p from a scene-level sign-flip permutation test (20000 draws); Holm adjustment over the main contrasts.", "",
      "| contrast | repeats test/ref | ΔSR | 95 % CI (scenes) | 95 % CI (episodes) | p | p Holm |", "|---|---|---|---|---|---|---|"]
for r in res:
    ph = "" if r["p_holm"] is None else f"{r['p_holm']:.4f}"
    md.append(f"| {r['name']} | {r['k_test']}/{r['k_ref']} | {f(r['dSR'])} | [{f(r['ci_scene'][0])}, {f(r['ci_scene'][1])}] | "
              f"[{f(r['ci_episode'][0])}, {f(r['ci_episode'][1])}] | {r['p']:.4f} | {ph} |")
md += ["", f"Self-agreement: Habitat ROS server {extra['hros_self_agreement']}, synchronous {extra['hsync_self_agreement']}, "
       f"C0 {extra['c0_self_agreement']}; C2 pairwise {extra['c2_pairwise_agreement']}"]
open("docs/paper/tables/T_clustered.md", "w").write("\n".join(md) + "\n")
print("\n".join(md))
