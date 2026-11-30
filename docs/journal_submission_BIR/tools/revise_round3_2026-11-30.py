#!/usr/bin/env python3
"""Round 3 (30 Nov 2026): results of the reviewer-requested experiments.
- contact-abort with one observation per action (c2cs_subset200_r1/r2): completes the executor x cadence 2x2
- C2-ps with body radius 0.23 m only (c2s_r23c10_subset200_r1/r2)
- native habitat-lab VLFM (vlfm_r1/r2); ASCENT native follows in round 4
Numbers from habitat_wmNav/docs/paper/tables/numbers_clustered.json (21 main contrasts, Holm) and the per-run records.
Run once:  python3 tools/revise_round3_2026-11-30.py"""
import json
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEX = ROOT / "manuscript" / "manuscript.tex"
NUM = ROOT.parent / "habitat_wmNav" / "docs" / "paper" / "tables" / "numbers_clustered.json"
s = TEX.read_text()
d = {c["name"]: c for c in json.load(open(NUM))["contrasts"]}
N = sum(1 for c in d.values() if c["family"] == "main")


def rep(old, new, count=1):
    global s
    n = s.count(old)
    if n != count:
        raise SystemExit(f"anchor found {n}x (expected {count}): {old[:90]!r}")
    s = s.replace(old, new)


def r1(x): return float(Decimal(str(x)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))
def sg(x): v = r1(x); return ("+" if v > 0 else ("$-$" if v < 0 else "")) + f"{abs(v):.1f}"
def ci(c): return f"[{sg(c['ci_scene'][0])}, {sg(c['ci_scene'][1])}]"
def P(p): return "$<$0.001" if p < 0.001 else f"{p:.3f}"

inter = d["interaction executor x cadence"]; ex_ps = d["executor under one observation per action: C2-ps vs contact-abort-ps"]
cad_ab = d["cadence under contact-abort: contact-abort-ps vs contact-abort"]; rad = d["radius 0.23 m: C2-ps-r23 vs C2-ps"]
rad0 = d["C2-ps-r23 vs C0"]; hros = d["front end in Habitat: H-ROS vs C0"]; hsy = d["sync release in Habitat: H-ROS-sync vs H-ROS"]

# ---- methods: conditions
rep(r"\textbf{C4-ps} is C2-ps with a wheeled TurtleBot 4 under gravity.",
    r"\textbf{C4-ps} is C2-ps with a wheeled TurtleBot 4 under gravity. Two conditions added during review complete the "
    r"design: \textbf{contact-abort-ps} combines the contact-abort executor with one observation per action, and "
    r"\textbf{C2-ps-r23} is C2-ps with the body radius raised to the navmesh-equivalent 0.23\,m and nothing else changed. "
    r"VLFM and ASCENT were also run in their own habitat-lab evaluation (\emph{native}), with their published settings.")
rep(r"VLFM and ASCENT run once in H-ROS and three times in C2-ps.}",
    r"VLFM and ASCENT run once in H-ROS, three times in C2-ps and twice in their native habitat-lab evaluation.}")
rep(r"C2-ps-sync & Gazebo & cylinder; final contract & 1 & both & GT & 3 \\",
    r"C2-ps-sync & Gazebo & cylinder; final contract & 1 & both & GT & 3 \\" + "\n"
    r"contact-abort-ps & Gazebo & cylinder; abort on contact & 1 & first & GT & 2 \\" + "\n"
    r"C2-ps-r23 & Gazebo & cylinder, r 0.23\,m; final contract & 1 & first & GT & 2 \\")
rep(r"Holm-adjusted over the 15 ApexNav contrasts", f"Holm-adjusted over the {N} ApexNav contrasts")

# ---- contrast table rebuilt with the new contrasts
ROWS = [("naive port: contact-abort vs C0", "Contact-abort $-$ C0 (naive port)"),
        ("executor: C2 vs contact-abort", "C2 $-$ contact-abort (executor, 4\\,Hz)"),
        ("cadence: C2-ps vs C2", "C2-ps $-$ C2 (cadence, final executor)"),
        ("executor under one observation per action: C2-ps vs contact-abort-ps", "C2-ps $-$ contact-abort-ps (executor, 1/action)"),
        ("cadence under contact-abort: contact-abort-ps vs contact-abort", "Contact-abort-ps $-$ contact-abort (cadence)"),
        ("interaction executor x cadence", "Executor $\\times$ cadence interaction"),
        ("contact-abort-ps vs C0", "Contact-abort-ps $-$ C0"),
        ("residual: C2-ps vs C0", "C2-ps $-$ C0"),
        ("C2-ps-sync vs C0", "C2-ps-sync $-$ C0"),
        ("radius 0.23 m: C2-ps-r23 vs C2-ps", "C2-ps-r23 $-$ C2-ps (radius 0.23\\,m)"),
        ("C2-ps-r23 vs C0", "C2-ps-r23 $-$ C0"),
        ("front end in Habitat: H-ROS vs C0", "H-ROS $-$ C0 (front end, first message)"),
        ("sync release in Habitat: H-ROS-sync vs H-ROS", "H-ROS-sync $-$ H-ROS (release rule, Habitat)"),
        ("H-ROS-sync vs C0", "H-ROS-sync $-$ C0"),
        ("same front end, synchronous release: C2-ps-sync vs H-ROS-sync", "C2-ps-sync $-$ H-ROS-sync (same front end)"),
        ("same front end, first-message release: C2-ps vs H-ROS", "C2-ps $-$ H-ROS (same front end)"),
        ("sync release in Gazebo: C2-ps-sync vs C2-ps", "C2-ps-sync $-$ C2-ps (release rule, Gazebo)"),
        ("exposure match: C2+exp vs C2", "C2 + exposure $-$ C2"),
        ("Habitat renderer: C2-hr vs C2", "C2-hr $-$ C2 (renderer)"),
        ("estimated pose: C3 vs C2", "C3 $-$ C2 (pose)"),
        ("C2 vs C0", "C2 $-$ C0")]
assert len(ROWS) == N, (len(ROWS), N)
rows = "\n".join(f"{lab} & {d[k]['k_test']}/{d[k]['k_ref']} & {sg(d[k]['dSR'])} & {ci(d[k])} & {P(d[k]['p'])} & {P(d[k]['p_holm'])} \\\\" for k, lab in ROWS)
i0 = s.index(r"\label{tab:contrasts}"); i0 = s.rindex(r"\caption{", 0, i0)
t0 = s.index(r"\midrule", i0) + len(r"\midrule") + 1; t1 = s.index(r"\bottomrule", t0)
s = s[:t0] + rows + "\n" + s[t1:]
rep(r"\caption{The 15 contrasts of the study on the 200-episode subset.", f"\\caption{{The {N} ApexNav contrasts on the 200-episode subset.")
rep(r"then Holm-adjusted over the 15 contrasts.", f"then Holm-adjusted over the {N} contrasts. Repeats: test/reference (for the interaction, the smaller repeat count on each side).")

# ---- main results table: the two new conditions
rep(r"C3 (SLAM pose) &", r"Contact-abort-ps & 2 & 61.8 $\pm$ 1.1 & 31.3 $\pm$ 0.3 & 9.2 & 8.9 & 45--50 & 26--30 & $-$14.8 [$-$21.0, $-$8.3] \\" + "\n"
    r"C2-ps-r23 & 2 & 68.5 $\pm$ 2.8 & 34.7 $\pm$ 1.1 & 5.6 & 3.7 & 18--23 & 41--43 & $-$8.0 [$-$13.5, $-$2.5] \\" + "\n" + r"C3 (SLAM pose) &")

# ---- results text
rep("Cadence also changes wedges and blocked forwards (Table~\\ref{tab:t3}), so it interacts with the executor; the missing combination, contact-abort with one observation per action, was not run.",
    "The missing cell of the 2$\\times$2 design, contact-abort with one observation per action, reaches 61.8\\,\\% over two "
    f"repeats (Table~\\ref{{tab:t3}}). With one observation per action the executor is worth {r1(ex_ps['dSR']):.1f} points, "
    f"against 10.5 at 4\\,Hz, and with contact-abort the cadence is worth {r1(cad_ab['dSR']):.1f} points {ci(cad_ab)}, against "
    f"8.7 with the final executor. The interaction is {sg(inter['dSR'])} points {ci(inter)}, so the two effects add up and "
    "their split does not depend on the order of the ablation.")
rep(r"With the navmesh-equivalent radius of 0.23\,m, success on 22 episodes of three scenes fell by 10.6 points (Section~\ref{sec:pose}).",
    r"With the navmesh-equivalent radius of 0.23\,m, success fell by 10.6 points on 22 episodes of three scenes and by "
    f"{abs(r1(rad['dSR'])):.1f}" + r" points on the full subset (Section~\ref{sec:pose}).")
rep("These scenes show no transfer gap, however, so the ablation cannot rule out a collision effect where the gap is.",
    "These three scenes show no transfer gap, so the radius was also tested on the full subset under C2-ps with the "
    "default mesh and clearance (C2-ps-r23, two repeats). It lowers success from 72.7 to 68.5\\,\\% "
    f"({sg(rad['dSR'])} points {ci(rad)}, not significant) and doubles contacts (5.6 against 2.7 per episode). Against C0 the "
    f"difference grows from $-$3.8 to {sg(rad0['dSR'])} points {ci(rad0)}, which is significant: with a body as wide as "
    "Habitat's eroded navigation mesh, the matched protocol no longer reaches Habitat's success.")
rep("and synchronous release recovers 5.3 of them.",
    f"and synchronous release recovers 5.3 of them (raw p = {hros['p']:.3f} and {hsy['p']:.3f}; {P(hros['p_holm'])} and "
    f"{P(hsy['p_holm'])} after Holm adjustment over the {N} contrasts).")
rep("Their Habitat reference is the Habitat ROS server (one run each), not their native habitat-lab evaluation, and only the "
    "matched protocol was run, so the executor and cadence effects were tested on ApexNav alone.",
    "Their Habitat reference is the Habitat ROS server (one run each), and only the matched protocol was run, so the "
    "executor and cadence effects were tested on ApexNav alone. In VLFM's native habitat-lab evaluation (two repeats with "
    "identical outcomes), VLFM reaches 64.5\\,\\% under the 0.2\\,m rule, against 63.5\\,\\% through the Habitat ROS server "
    "(+1.0 points [$-$3.5, +5.5], episode-level), so the server reproduces the native evaluation. Under VLFM's own 0.1\\,m "
    "success radius its native success is 43.0\\,\\%; 43 of its stops lie between 0.1 and 0.2\\,m from a view point.")
rep("With release on the first message, the ROS front end costs ApexNav 8.0 points inside Habitat; with synchronous release the cost is 2.8 points and not significant.",
    f"With release on the first message, the ROS front end costs ApexNav 8.0 points inside Habitat (raw p = {hros['p']:.3f}, "
    f"{P(hros['p_holm'])} after Holm adjustment); with synchronous release the cost is 2.8 points and not significant.")

# ---- limitations and conclusion
rep(r"The ablation was run in one order. Three combinations were not run: contact-abort with one observation per action, the navmesh-equivalent radius on the full subset, and the rendering and pose tests at one observation per action. The matched-protocol result therefore holds for the 0.18\,m body, and the rendering result for the 4\,Hz cadence. VLFM and ASCENT were compared with the Habitat ROS server, not with their native evaluation.",
    r"Rendering and pose were tested only at the 4\,Hz cadence, and the navmesh-equivalent radius only with one "
    r"observation per action. The four runs added during review shared the perception servers with the native Habitat "
    r"evaluations, which raised their mean perception wait from 0.25 to 0.4\,s without timeouts.")
rep("Most of the loss comes from the executor's blocked-move semantics and from the perception cadence.",
    f"Most of the loss comes from the executor's blocked-move semantics and from the perception cadence, whose effects add "
    f"up (interaction {sg(inter['dSR'])} points).")
rep("within an interval that excludes losses larger than 6.0 points.",
    f"within an interval that excludes losses larger than 6.0 points. A body as wide as Habitat's eroded navigation mesh "
    f"lowers success by a further {abs(r1(rad['dSR'])):.1f} points.")
TEX.write_text(s)
print(f"round 3 applied ({N} contrasts)")
