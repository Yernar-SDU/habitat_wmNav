#!/usr/bin/env python
"""Headline summary of the frozen-subset conditions: one row per condition (repeats pooled), paired SR differences to Habitat C0
with 95 % bootstrap CIs, and the single-column decomposition figure (Fig. 3 of the manuscript).
   ~/miniconda3/envs/apexnav/bin/python docs/paper/make_headline.py
Writes docs/paper/tables/T3c_headline.md, docs/paper/tables/numbers_headline.json and
docs/paper/latex/figures/fig13_decomposition_print.{pdf,png} (FIGDIR overrides the figure directory)."""
import glob, json, os, random, statistics as st, sys
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); os.chdir(ROOT)
sys.path.insert(0, "gazebo_track/analysis"); from paper_tables import habitat_subset, gazebo_run, APEX, mcnemar_p, fmt_p
FIGDIR = os.environ.get("FIGDIR", "docs/paper/latex/figures"); os.makedirs(FIGDIR, exist_ok=True)
plt.rcParams.update({"font.size": 7, "axes.labelsize": 7, "xtick.labelsize": 6.6, "ytick.labelsize": 6.8, "font.family": "DejaVu Sans"})

sub = json.load(open("data/gazebo/subset200.json"))
ref = habitat_subset(f"{APEX}/c0_subset200/record.txt", sub)
hab_rep = [habitat_subset(f, sub) for f in sorted(glob.glob(f"{APEX}/c0_subset200_rep*/record.txt"))]
def gz(pattern): return [r for r in (gazebo_run(d) for d in sorted(glob.glob(pattern)) if os.path.isdir(d)) if len(r) >= 200]
COND = [  # code, label in the table, label in the figure, runs, parent condition (for the decomposition arrows)
    ("C0", "Habitat C0", "Habitat C0", [ref], None),
    ("C0rep", "Habitat C0 repeat", "Habitat C0, repeat", hab_rep, None),
    # the same agent process through the Habitat ROS server (habitat_iface_sim): ApexNav's ROS perception node, as in every Gazebo
    # condition (planner released on the first perception message), and with synchronous release (both results awaited)
    ("hros", "Habitat, ApexNav ROS node", "Habitat, ROS front end", gz("logs/gz/hab_apexnav_srv_r*"), "C0"),
    ("hsync", "Habitat, ROS node, synchronous", "Habitat, ROS front end, sync", gz("logs/gz/hab_apexnav_srv_syncall_r*"), "hros"),
    ("abort", "Gz contact-abort executor", "Gz contact-abort", gz("logs/gz/c2c_subset200_r*"), None),
    ("C2", "Gz C2 (final executor)", "Gz C2 (final executor)", gz("logs/gz/c2p_subset200_r*"), "abort"),
    ("exp", "C2, exposure-matched", "C2 + exposure match", gz("logs/gz/c2g_subset200_r*"), "C2"),
    ("hr", "C2-hr, Habitat renderer", "C2-hr (Habitat pixels)", gz("logs/gz/c2h_subset200_r*"), "C2"),
    ("ps", "C2-ps, 1 observation/action", "C2-ps (1 obs./action)", gz("logs/gz/c2s_subset200_r*"), "C2"),
    ("ysync", "C2-ps, synchronous release", "C2-ps, sync release", gz("logs/gz/c2y_subset200_r*"), "ps"),   # planner waits for both perception results
    ("C3", "C3, SLAM Toolbox pose", "C3 (estimated pose)", gz("logs/gz/c3p_subset200_r1"), "C2"),
]
keys = sorted(ref)
for code, _, _, runs, _ in COND: assert runs and all(all(k in r for k in keys) for r in runs), code

from decimal import Decimal, ROUND_HALF_UP
def r1(x):   # round half up (73.25 -> 73.3) so that differences of rounded means add up
    return float(Decimal(repr(round(x, 9))).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))
def f1(x, sign=False): v = r1(x); return (f"{v:+.1f}" if sign else f"{v:.1f}").replace("-0.0", "0.0")
def ep_success(runs): return [st.mean(float(r[k]["success"]) for r in runs) for k in keys]   # per-episode success, averaged over repeats
def boot(vals, n=2000, seed=0):
    rng = random.Random(seed); m = len(vals); bs = sorted(st.mean(vals[rng.randrange(m)] for _ in range(m)) for _ in range(n))
    return bs[int(0.025 * n)], bs[int(0.975 * n) - 1]
def rng_txt(xs, fmt=None):
    lo, hi = min(xs), max(xs); F = (lambda v: f1(v)) if fmt is None else fmt.format
    return F(lo) if abs(hi - lo) < 1e-9 else F(lo) + "–" + F(hi)
def wedged(r): return sum(1 for v in r.values() if v.get("wedge"))
def fp(r): return sum(1 for v in r.values() if v.get("cls") == "false_positive")

h = [float(ref[k]["success"]) for k in keys]; out = {}; rows = []
for code, lab, flab, runs, parent in COND:
    sr = [100 * st.mean(v["success"] for v in r.values()) for r in runs]; spl = [100 * st.mean(v["spl"] for v in r.values()) for r in runs]
    g = ep_success(runs); ci_sr = [100 * x for x in boot(g)]
    d = [a - b for a, b in zip(g, h)]; ci_d = [100 * x for x in boot(d)]
    ag, ho, go, pm = [], [], [], []
    for r in runs:
        a = [ref[k]["success"] for k in keys]; b = [r[k]["success"] for k in keys]
        ag.append(100 * st.mean(x == y for x, y in zip(a, b))); ho.append(sum(x and not y for x, y in zip(a, b))); go.append(sum(y and not x for x, y in zip(a, b))); pm.append(mcnemar_p(ho[-1], go[-1]))
    phys = runs[0][keys[0]].get("collisions") is not None and code not in ("hros", "hsync")   # Habitat-server runs: no physical body
    o = dict(k=len(runs), SR=sr, SR_mean=st.mean(sr), SR_sd=st.stdev(sr) if len(sr) > 1 else None, SR_ci=ci_sr, SPL_mean=st.mean(spl), SPL_sd=st.stdev(spl) if len(spl) > 1 else None,
             dSR=100 * st.mean(d), dSR_ci=ci_d, agree=ag, hab_only=ho, gz_only=go, mcnemar=pm, FP=[fp(r) for r in runs])
    if phys: o.update(contacts=st.mean(st.mean(v["collisions"] for v in r.values()) for r in runs), blocked=st.mean(st.mean(v["blocked"] for v in r.values()) for r in runs), wedged=[wedged(r) for r in runs])
    out[code] = o
    ms = lambda m, s: f1(m) + (f" ± {f1(s)}" if s is not None else "")
    rows.append([lab, str(len(runs)), " / ".join(f1(x) for x in sr), ms(o["SR_mean"], o["SR_sd"]), ms(o["SPL_mean"], o["SPL_sd"]),
                 f1(o['contacts']) if phys else "—", f1(o['blocked']) if phys else "—", rng_txt(o["wedged"], "{:d}") if phys else "—", rng_txt(o["FP"], "{:d}"),
                 "—" if code == "C0" else rng_txt(ag), "—" if code == "C0" else f"{f1(o['dSR'], 1)} [{f1(ci_d[0], 1)}, {f1(ci_d[1], 1)}]",
                 "—" if code == "C0" else (fmt_p(max(pm)) if max(pm) < 0.001 or len(pm) == 1 else f"{fmt_p(min(pm))}–{fmt_p(max(pm))}")])
# paired differences between Gazebo conditions (the decomposition steps)
steps = {}
for a, b in [("abort", "C2"), ("C2", "ps"), ("C2", "exp"), ("C2", "hr"), ("C2", "C3"), ("C0", "hros"), ("hros", "hsync"), ("hros", "ps"), ("ps", "ysync"), ("hsync", "ysync")]:
    ga, gb = ep_success(dict((c, r) for c, _, _, r, _ in COND)[a]), ep_success(dict((c, r) for c, _, _, r, _ in COND)[b])
    d = [y - x for x, y in zip(ga, gb)]; steps[f"{b}-{a}"] = dict(d=100 * st.mean(d), ci=[100 * x for x in boot(d)])
out["steps"] = steps
HEAD = ["condition", "repeats", "SR % per repeat", "SR %", "SPL %", "contacts/ep", "blocked/ep", "wedged", "false-positive stops", "agree with C0 %", "ΔSR vs C0 [95 % CI]", "McNemar p vs C0"]
md = ["# T3c — Frozen subset (200 episodes, 36 scenes): one row per condition", "",
      "SR and SPL: mean ± sd over repeats; contacts and blocked forwards per episode, averaged over repeats; wedged and false-positive stops: episodes per repeat (range);",
      "agreement and McNemar p: each repeat against Habitat C0 on identical episodes; ΔSR: paired difference to C0 of the per-episode success averaged over repeats, 95 % bootstrap CI (2000 resamples).", "",
      "| " + " | ".join(HEAD) + " |", "|" + "---|" * len(HEAD)] + ["| " + " | ".join(r) + " |" for r in rows]
md += ["", "## Paired steps between Gazebo conditions (percentage points, per-episode success averaged over repeats, 95 % bootstrap CI)", ""]
md += [f"- {k}: {f1(v['d'], 1)} [{f1(v['ci'][0], 1)}, {f1(v['ci'][1], 1)}]" for k, v in steps.items()]
open("docs/paper/tables/T3c_headline.md", "w").write("\n".join(md) + "\n"); json.dump(out, open("docs/paper/tables/numbers_headline.json", "w"), indent=1)
print("\n".join(md))

# ------------------------------------------------------------------ Fig. 3: decomposition (single column, drawn at print width)
FIG = [c for c in COND if c[0] not in ("hsync", "C0rep", "ysync")]; lab_of = {c[0]: c[2] for c in COND}; par_of = {c[0]: c[4] for c in COND}
COL = {"C0": "#1f4e79", "C0rep": "#5b7fa6", "hros": "#5b7fa6", "abort": "#c0392b", "C2": "#1b7f6b", "exp": "#6c9a8b", "hr": "#6c9a8b", "ps": "#1b7f6b", "C3": "#6f6f6f"}
fig = plt.figure(figsize=(3.45, 2.25)); ax = fig.add_axes([0.335, 0.17, 0.335, 0.74]); ys = {c[0]: len(FIG) - 1 - i for i, c in enumerate(FIG)}
hab = out["C0"]["SR_mean"]; ax.axvline(hab, color="#1f4e79", lw=0.8, ls="--", zorder=1)
note = {"hros": ("front end", "hros-C0"), "C2": ("executor", "C2-abort"), "ps": ("cadence", "ps-C2"), "C3": ("pose", "C3-C2"), "exp": ("exposure", "exp-C2"), "hr": ("renderer", "hr-C2")}
for code, _, _, runs, parent in FIG:
    o = out[code]; y = ys[code]
    if parent:   # arrow from the parent condition's mean: the effect of the one thing this condition changes
        p = out[parent]["SR_mean"]; ax.annotate("", xy=(o["SR_mean"], y), xytext=(p, y), arrowprops=dict(arrowstyle="-|>", lw=0.7, color="#9a9a9a", shrinkA=0, shrinkB=3.2), zorder=2)
        name, sk = note[code]; big = abs(o["SR_mean"] - p) > 5
        lx, ha = ((p - 0.9), "right") if abs(p - hab) < 1e-9 else ((o["SR_mean"] + p) / 2, "center")   # keep labels clear of the dashed C0 line
        ax.text(lx, y + 0.2, f"{name} {f1(steps[sk]['d'], 1)}".replace("-", "−"), ha=ha, va="bottom", fontsize=5.8, color="#555555")
    if o["k"] > 1: ax.plot(o["SR"], [y] * o["k"], "|", ms=4.5, mew=0.8, color="#222222", zorder=3)
    ax.plot(o["SR_mean"], y, "o", ms=4.0, color=COL[code], zorder=4)
    txt = "reference" if code == "C0" else f"{f1(o['dSR'], 1)} [{f1(o['dSR_ci'][0], 1)}, {f1(o['dSR_ci'][1], 1)}]".replace("-", "−")
    ax.text(1.04, y, txt, transform=ax.get_yaxis_transform(), va="center", ha="left", fontsize=5.9, color="#222222")
ax.text(1.04, len(FIG) - 0.45, "ΔSR vs C0 [95 % CI]", transform=ax.get_yaxis_transform(), va="bottom", ha="left", fontsize=5.9, fontweight="bold")
ax.set_yticks([ys[c[0]] for c in FIG]); ax.set_yticklabels([lab_of[c[0]] for c in FIG])
for tl, c in zip(ax.get_yticklabels(), FIG): tl.set_color(COL[c[0]])
ax.set_ylim(-0.6, len(FIG) - 0.45); ax.set_xlim(48, 80); ax.set_xticks([50, 55, 60, 65, 70, 75, 80]); ax.set_xlabel("success rate (%), 200 episodes", labelpad=1.5)
ax.grid(axis="x", alpha=0.25, lw=0.5); ax.spines[["top", "right"]].set_visible(False); ax.tick_params(axis="y", length=0, pad=2)
fig.savefig(f"{FIGDIR}/fig13_decomposition_print.pdf"); fig.savefig(f"{FIGDIR}/fig13_decomposition_print.png", dpi=220)
print("fig13_decomposition_print")
