#!/usr/bin/env python
"""Result figures from the completed runs (re-run at milestones; apexnav env python):
   F6 agreement (2x2 per repeat + SPL scatter), F7 repeatability, F8 renderer study, F9 failure taxonomy, F10 collision ablation,
   F11 step timing, F12 per-scene gap. Reuses the loaders of gazebo_track/analysis/paper_tables.py.
   ~/miniconda3/envs/apexnav/bin/python docs/paper/make_result_figures.py"""
import glob, json, os, statistics as st, sys
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt, matplotlib.image as mpimg
NOTITLE = bool(os.environ.get("NOTITLE"))
PRINT = bool(os.environ.get("PRINT"))
SFX = "_print" if PRINT else ""
def suptitle(fig, *a, **k):
    return None if os.environ.get("NOTITLE") else fig.suptitle(*a, **k)

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); os.chdir(ROOT)
sys.path.insert(0, "gazebo_track/analysis"); from paper_tables import habitat_subset, gazebo_run, CLASSES, CLASS_LABEL, APEX, restrict, boot_ci
OUT = os.environ.get("FIGDIR", "docs/paper/figures"); os.makedirs(OUT, exist_ok=True)
CAT_COL = {"bed": "#264653", "chair": "#2a9d8f", "plant": "#8ab17d", "sofa": "#e9c46a", "toilet": "#f4a261", "tv_monitor": "#e76f51"}
CAT_NAME = {"tv_monitor": "TV"}   # display name of an HM3D category where it is not a plain word
CLS_COL = {"success": "#2a9d8f", "false_positive": "#e76f51", "no_frontier": "#8ab17d", "stuck": "#f4a261", "step_budget": "#264653", "other": "#999999"}

sub = json.load(open("data/gazebo/subset200.json"))
ref = habitat_subset(f"{APEX}/c0_subset200/record.txt", sub)
run_dirs = sorted(d for d in glob.glob("logs/gz/c2p_subset200_r*") if os.path.isdir(d)); runs = [gazebo_run(d) for d in run_dirs]; names = [d[-2:] for d in run_dirs]
c3 = gazebo_run("logs/gz/c3p_subset200_r1")
c2c = gazebo_run("logs/gz/c2c_subset200_r1") if os.path.isdir("logs/gz/c2c_subset200_r1") else {}
c2g = [(f"Gazebo C2 exposure-matched r{i}", gazebo_run(d)) for i, d in enumerate(sorted(d for d in glob.glob("logs/gz/c2g_subset200_r*") if os.path.isdir(d)), 1)]; c2g = [(n, r) for n, r in c2g if len(r) >= 200]   # only complete exposure-matched repeats appear in the paper figure
c2h = [(f"Gazebo C2 render swap r{i}", gazebo_run(d)) for i, d in enumerate(sorted(d for d in glob.glob("logs/gz/c2h_subset200_r*") if os.path.isdir(d)), 1)]; c2h = [(n, r) for n, r in c2h if len(r) >= 200]
c2s = [(f"Gazebo C2 one obs/step r{i}", gazebo_run(d)) for i, d in enumerate(sorted(d for d in glob.glob("logs/gz/c2s_subset200_r*") if os.path.isdir(d)), 1)]; c2s = [(n, r) for n, r in c2s if len(r) >= 200]
keys = sorted(k for k in ref if all(k in r for r in runs)); print(f"{len(keys)} episodes paired across Habitat and {len(runs)} repeats; C3 {len(c3)}; contact-mode {len(c2c)}")
gz_mean_s = {k: st.mean(r[k]["success"] for r in runs) for k in keys}; gz_mean_spl = {k: st.mean(r[k]["spl"] for r in runs) for k in keys}

# ---------------- F6: agreement ----------------
fig, axes = plt.subplots(1, len(runs) + 1, figsize=(3.0 * len(runs) + 5, 3.6), gridspec_kw={"width_ratios": [1] * len(runs) + [1.9]})
for ax, r, n in zip(axes, runs, names):
    m = [[sum(1 for k in keys if ref[k]["success"] == h and r[k]["success"] == g) for g in (True, False)] for h in (True, False)]
    ax.imshow(m, cmap="Blues", vmin=0, vmax=len(keys)); ax.set_xticks([0, 1]); ax.set_xticklabels(["Gz success", "Gz fail"], fontsize=8); ax.set_yticks([0, 1]); ax.set_yticklabels(["Hab success", "Hab fail"], fontsize=8)
    for i in range(2):
        for j in range(2): ax.text(j, i, m[i][j], ha="center", va="center", fontsize=11, color="white" if m[i][j] > len(keys) / 2 else "black")
    agree = (m[0][0] + m[1][1]) / len(keys); ax.set_title(f"repeat {n}: agreement {100*agree:.0f} %\nHab-only {m[0][1]}, Gz-only {m[1][0]}", fontsize=8.5)
ax = axes[-1]
for c in CAT_COL:
    ks = [k for k in keys if ref[k]["category"] == c]
    ax.scatter([ref[k]["spl"] for k in ks], [gz_mean_spl[k] for k in ks], s=16, color=CAT_COL[c], label=CAT_NAME.get(c, c), alpha=0.85, edgecolor="none")
ax.plot([0, 1], [0, 1], "--", color="#888888", lw=0.8); ax.set_xlabel("Habitat SPL", fontsize=8); ax.set_ylabel(f"Gazebo SPL (mean of {len(runs)} repeats)", fontsize=8); ax.tick_params(labelsize=7); ax.legend(fontsize=6.5, ncol=2); ax.set_aspect("equal"); ax.set_xlim(-0.02, 1.02); ax.set_ylim(-0.02, 1.02)
ax.set_title(f"per-episode SPL, {len(keys)} episodes", fontsize=8.5)
suptitle(fig, "Fig. 6 — Paired Habitat C0 vs Gazebo C2 (final executor, GT pose) on the frozen 200-episode subset", fontsize=9.5)
fig.tight_layout(); fig.savefig(f"{OUT}/fig6_agreement.png", dpi=165); fig.savefig(f"{OUT}/fig6_agreement.pdf"); print("fig6")

# ---------------- F7: repeatability ----------------
fig, axes = plt.subplots(1, 2, figsize=(9.5, 3.5), gridspec_kw={"width_ratios": [1.2, 1]})
ax = axes[0]; K = len(runs)
for hi, (hlab, hv) in enumerate([("Habitat success", True), ("Habitat failure", False)]):
    ks = [k for k in keys if ref[k]["success"] == hv]; bottom = 0
    for j in range(K, -1, -1):
        n = sum(1 for k in ks if sum(r[k]["success"] for r in runs) == j)
        ax.bar(hi, n, 0.6, bottom=bottom, color=plt.cm.RdYlGn(j / K), edgecolor="white"); 
        if n: ax.text(hi, bottom + n / 2, f"{j}/{K} Gz successes: {n}", ha="center", va="center", fontsize=7.5)
        bottom += n
    ax.text(hi, bottom + 3, f"n = {len(ks)}", ha="center", fontsize=8)
ax.set_xticks([0, 1]); ax.set_xticklabels(["episodes Habitat solved", "episodes Habitat failed"], fontsize=8.5); ax.set_ylabel("episodes", fontsize=8); ax.tick_params(labelsize=7); ax.set_ylim(0, max(sum(1 for k in keys if ref[k]["success"]), 1) * 1.12)
ident = sum(1 for k in keys if len({r[k]["success"] for r in runs}) == 1); ax.set_title(f"outcome across {K} Gazebo repeats — identical in {100*ident/len(keys):.0f} % of episodes", fontsize=8.5)
ax = axes[1]; sds = [100 * st.pstdev([r[k]["spl"] for r in runs]) for k in keys]; means = [100 * gz_mean_spl[k] for k in keys]
ax.scatter(means, sds, s=12, color="#264653", alpha=0.7, edgecolor="none"); ax.set_xlabel("mean Gazebo SPL over repeats (%)", fontsize=8); ax.set_ylabel("SPL sd across repeats (points)", fontsize=8); ax.tick_params(labelsize=7)
ax.set_title(f"per-episode SPL spread: mean sd {st.mean(sds):.1f} points", fontsize=8.5); ax.grid(alpha=0.3)
suptitle(fig, "Fig. 7 — Run-to-run variance of the same agent on identical episodes (Gazebo C2, three repeats)", fontsize=9.5)
fig.tight_layout(); fig.savefig(f"{OUT}/fig7_repeatability.png", dpi=165); fig.savefig(f"{OUT}/fig7_repeatability.pdf"); print("fig7")

# ---------------- F9: failure taxonomy ----------------
conds = [("Habitat C0", ref)] + [(f"Gazebo C2 {n}", r) for r, n in zip(runs, names)] + ([("Gazebo C3 slam", c3)] if c3 else []) + ([(f"Gazebo contact-abort" + (f" (n={len(c2c)})" if len(c2c) < 200 else ""), c2c)] if len(c2c) >= 30 else []) + c2g + c2h + c2s
fig, ax = plt.subplots(figsize=(1.4 * len(conds) + 3, 3.8)); x = range(len(conds))
for ci, (name, rows) in enumerate(conds):
    bottom = 0; n = len(rows)
    for c in CLASSES:
        v = 100 * sum(1 for r in rows.values() if r["cls"] == c) / n
        ax.bar(ci, v, 0.65, bottom=bottom, color=CLS_COL[c], edgecolor="white", label=CLASS_LABEL[c] if ci == 0 else None)
        if v >= 4: ax.text(ci, bottom + v / 2, f"{v:.0f}", ha="center", va="center", fontsize=7, color="white" if c in ("success", "step_budget") else "black")
        bottom += v
    w = sum(1 for r in rows.values() if r["wedge"]); 
    if any(r["blocked"] is not None for r in rows.values()): ax.text(ci, 101, f"wedged {w}", ha="center", fontsize=7, color="#7f0000")
ax.set_xticks(list(x)); ax.set_xticklabels([n for n, _ in conds], fontsize=7.5, rotation=20, ha="right"); ax.set_ylabel("% of episodes", fontsize=8); ax.set_ylim(0, 108); ax.tick_params(labelsize=7)
ax.legend(fontsize=7, loc="upper left", bbox_to_anchor=(1.01, 1.0)); ax.set_title("" if NOTITLE else "Outcome classes per condition (frozen subset, 200 episodes); 'wedged' = ≥10 blocked forwards", fontsize=9)
fig.tight_layout(); fig.savefig(f"{OUT}/fig9_taxonomy.png", dpi=165); fig.savefig(f"{OUT}/fig9_taxonomy.pdf"); print("fig9")

# ---------------- F10: collision ablation ----------------
if os.path.exists("data/gazebo/subset_col3.json"):
    col = json.load(open("data/gazebo/subset_col3.json")); ck = [(e["scene_id"], int(e["index"])) for e in col["episodes"]]
    variants = [("decimated mesh\nr 0.18, clear. 0.10\n(baseline)", [restrict(r, ck) for r in runs]), ("full-res mesh\nr 0.18, clear. 0.20", [gazebo_run(d) for d in sorted(glob.glob("logs/gz/c2p_col3_c20fc_r*"))]),
                ("full-res mesh\nr 0.23, clear. 0.20", [gazebo_run(d) for d in sorted(glob.glob("logs/gz/c2p_col3_r23fc_r*"))])]
    variants = [(n, [r for r in rs if r]) for n, rs in variants]; variants = [(n, rs) for n, rs in variants if rs]
    fig, axes = plt.subplots(1, 3, figsize=(10, 3.3))
    for ax, (metric, f, lab) in zip(axes, [("SR", lambda v: 100 * st.mean(x["success"] for x in v), "success rate (%)"), ("contacts", lambda v: st.mean(x["collisions"] for x in v), "contacts per episode"), ("blocked", lambda v: st.mean(x["blocked"] for x in v), "blocked forwards per episode")]):
        vals = [[f(list(r.values())) for r in rs] for _, rs in variants]
        ax.bar(range(len(variants)), [st.mean(v) for v in vals], 0.6, yerr=[st.stdev(v) if len(v) > 1 else 0 for v in vals], capsize=4, color=["#2a9d8f", "#8ab17d", "#e76f51"][:len(variants)])
        for i, v in enumerate(vals): ax.scatter([i] * len(v), v, color="black", s=10, zorder=3)
        if metric == "SR": ax.axhline(100 * st.mean(ref[k]["success"] for k in ck if k in ref), ls="--", color="#264653", lw=1); ax.text(len(variants) - 0.5, 100 * st.mean(ref[k]["success"] for k in ck if k in ref) + 1.5, "Habitat C0", fontsize=7, ha="right", color="#264653")
        ax.set_xticks(range(len(variants))); ax.set_xticklabels([n for n, _ in variants], fontsize=7.5); ax.set_ylabel(lab, fontsize=8); ax.tick_params(labelsize=7); ax.grid(axis="y", alpha=0.3)
    suptitle(fig, f"Fig. 10 — Collision-model ablation on {col['n']} episodes of 3 scenes, progress executor, mean ± sd over 3 repeats (dots = repeats)", fontsize=9)
    fig.tight_layout(); fig.savefig(f"{OUT}/fig10_collision.png", dpi=165); fig.savefig(f"{OUT}/fig10_collision.pdf"); print("fig10")

# ---------------- F8: renderer ----------------
P = []
for f in sorted(glob.glob("logs/eb/subset20/*/pairs.json")):
    for p in json.load(open(f)): p["_scene"] = os.path.basename(os.path.dirname(f)); P.append(p)
if P:
    fig = plt.figure(figsize=(13, 4.2)); gs = fig.add_gridspec(1, 3, width_ratios=[1.1, 1.0, 1.5], wspace=0.35)
    ax = fig.add_subplot(gs[0, 0]); h = [p["cos_hab"][k] for p in P for k in p["cos_hab"]]; g = [p["cos_gz"][k] for p in P for k in p["cos_hab"]]; gm = [p["cos_gz_matched"][k] for p in P for k in p["cos_hab"]]
    ax.scatter(h, g, s=6, color="#bbbbbb", label="Gazebo raw", alpha=0.7, edgecolor="none"); ax.scatter(h, gm, s=6, color="#2a9d8f", label="Gazebo brightness-matched", alpha=0.7, edgecolor="none")
    lo, hi = min(h + g), max(h + g); ax.plot([lo, hi], [lo, hi], "--", color="#555555", lw=0.8); ax.set_xlabel("BLIP-2 ITM cosine, Habitat render", fontsize=8); ax.set_ylabel("BLIP-2 ITM cosine, Gazebo render", fontsize=8); ax.tick_params(labelsize=7); ax.legend(fontsize=7)
    from paper_tables import pearson; ax.set_title(f"{len(P)} poses × 6 prompts\nr = {pearson(h, g):.2f} raw, {pearson(h, gm):.2f} brightness-matched", fontsize=8)
    ax = fig.add_subplot(gs[0, 1]); jac = [len(set(p["yolo_hab"]) & set(p["yolo_gz"])) / len(set(p["yolo_hab"]) | set(p["yolo_gz"])) if (set(p["yolo_hab"]) | set(p["yolo_gz"])) else 1.0 for p in P]
    ax.hist(jac, bins=[0, 0.2, 0.4, 0.6, 0.8, 1.0001], color="#264653", edgecolor="white"); ax.set_xlabel("YOLOv7 label-set Jaccard (Habitat vs Gazebo)", fontsize=8); ax.set_ylabel("poses", fontsize=8); ax.tick_params(labelsize=7)
    ax.set_title(f"identical label sets on {100*st.mean(j == 1.0 for j in jac):.0f} % of poses\nmean Jaccard {st.mean(jac):.2f}", fontsize=8)
    ax = fig.add_subplot(gs[0, 2]); ex = [d for d in ["logs/eb/subset20/00810-CrMo8WxCyVb/pair_00.png", "logs/eb/subset20/00831-yr17PDCnDDW/pair_00.png"] if os.path.exists(d)]
    if ex:
        ims = [mpimg.imread(e) for e in ex]; import numpy as np; W = max(i.shape[1] for i in ims); canvas = np.ones((sum(i.shape[0] for i in ims) + 6 * (len(ims) - 1), W, 3)); y = 0
        for i in ims: canvas[y:y + i.shape[0], :i.shape[1]] = i[..., :3]; y += i.shape[0] + 6
        ax.imshow(canvas); ax.axis("off"); ax.set_title("same pose, Habitat (left) | Gazebo (right)\nscene 00810 (SSIM 0.76) and 00831 (SSIM 0.31)", fontsize=8)
    suptitle(fig, "Fig. 8 — Renderer comparison at identical poses (20 scenes × 12 poses): brightness explains most of the VLM-score shift; detector label sets still differ on half the poses", fontsize=9, y=1.02)
    fig.savefig(f"{OUT}/fig8_renderer.png", dpi=165, bbox_inches="tight"); fig.savefig(f"{OUT}/fig8_renderer.pdf", bbox_inches="tight"); print("fig8")

# ---------------- F11: step timing (Gazebo r1) ----------------
recs = []
for f in glob.glob("logs/gz/c2p_subset200_r1/**/ep_*.json", recursive=True):
    if os.sep + "invalid" not in f: recs.append(json.load(open(f)))
NAMES = {0: "stop", 1: "forward", 2: "turn L", 3: "turn R", 4: "look down", 5: "look up"}   # evaluator action ids (executor.py NAMES)
ex = {}; perc = []; plan = []
for r in recs:
    for a in r["actions"]:
        ex.setdefault(NAMES.get(a[0], str(a[0])), []).append(a[3]); perc.append(a[4]); plan.append(a[5])
fig, axes = plt.subplots(1, 3, figsize=(11, 3.3))
ax = axes[0]; labs = [k for k in ["forward", "turn L", "turn R", "look down", "look up"] if k in ex]; ax.boxplot([ex[k] for k in labs], showfliers=False); ax.set_xticklabels(labs, fontsize=8); ax.set_ylabel("execution time per action (s)", fontsize=8); ax.tick_params(labelsize=7); ax.set_title("executor (Gazebo, GT pose)", fontsize=8.5)
ax = axes[1]; ax.hist([min(p, 15) for p in perc], bins=40, color="#2a9d8f"); ax.set_yscale("log"); ax.set_xlabel("perception sync wait after the action (s)", fontsize=8); ax.set_ylabel("steps", fontsize=8); ax.tick_params(labelsize=7); ax.set_title(f"median {st.median(perc):.2f} s, p99 {sorted(perc)[int(0.99*len(perc))]:.1f} s, at cap (15 s): {sum(1 for p in perc if p >= 14.9)}", fontsize=8.5)
ax = axes[2]; ax.hist([min(p, 10) for p in plan], bins=40, color="#264653"); ax.set_yscale("log"); ax.set_xlabel("wait for the planner's next action (s)", fontsize=8); ax.tick_params(labelsize=7); ax.set_title(f"median {st.median(plan):.2f} s, p99 {sorted(plan)[int(0.99*len(plan))]:.1f} s", fontsize=8.5)
hab_wall = st.mean(v["wall"] for v in ref.values()); gz_wall = st.mean(v["wall"] for v in runs[0].values()) if runs else float("nan")
suptitle(fig, f"Fig. 11 — Step timing in Gazebo ({len(recs)} episodes, {sum(len(r['actions']) for r in recs)} steps). Wall time per episode: Habitat {hab_wall:.0f} s, Gazebo {gz_wall:.0f} s", fontsize=9)
fig.tight_layout(); fig.savefig(f"{OUT}/fig11_timing.png", dpi=165); fig.savefig(f"{OUT}/fig11_timing.pdf"); print("fig11")

# ---------------- F12: per-scene gap ----------------
scenes = sorted({k[0] for k in keys}); rows = []
for s in scenes:
    ks = [k for k in keys if k[0] == s]; hs = st.mean(ref[k]["success"] for k in ks); gs = st.mean(gz_mean_s[k] for k in ks)
    rows.append((s, len(ks), 100 * hs, 100 * gs, 100 * (st.mean(c3[k]["success"] for k in ks if k in c3) if c3 and all(k in c3 for k in ks) else float("nan"))))
rows.sort(key=lambda r: r[3] - r[2])
fig, ax = plt.subplots(figsize=(7.1, 3.1) if PRINT else (12, 3.8)); x = range(len(rows))
ax.bar(x, [r[3] - r[2] for r in rows], 0.7, color=["#e76f51" if r[3] < r[2] else "#2a9d8f" for r in rows], label="Gazebo C2 (mean of repeats) − Habitat C0")
if c3: ax.plot(x, [r[4] - r[2] for r in rows], "kx", ms=5, label="Gazebo C3 (SLAM pose) − Habitat C0")
ax.axhline(0, color="#333333", lw=0.8); ax.set_xticks(list(x)); ax.set_xticklabels([f"{r[0][:5]} ({r[1]})" for r in rows], fontsize=6.5 if PRINT else 6.3, rotation=90); ax.set_ylabel("Δ success rate (points)", fontsize=8); ax.tick_params(axis="y", labelsize=7); ax.legend(fontsize=6.8, loc="lower right", frameon=True); ax.grid(axis="y", alpha=0.3); ax.set_xlim(-0.7, len(rows) - 0.3)
ax.set_xlabel("scene (episodes in the subset)", fontsize=7.5)
neg = sum(1 for r in rows if r[3] < r[2]); ax.set_title("" if NOTITLE else f"Per-scene transfer gap, 36 scenes: Gazebo below Habitat on {neg}, above on {sum(1 for r in rows if r[3] > r[2])}, equal on {sum(1 for r in rows if r[3] == r[2])}", fontsize=9)
fig.tight_layout(); fig.savefig(f"{OUT}/fig12_per_scene{SFX}.png", dpi=165); fig.savefig(f"{OUT}/fig12_per_scene{SFX}.pdf"); print("fig12")
print("worst scenes (ΔSR):", [(r[0][:5], r[1], round(r[3] - r[2])) for r in rows[:6]]); print("best:", [(r[0][:5], r[1], round(r[3] - r[2])) for r in rows[-4:]])

# ================= single-column variants for the two-column manuscript (same data, stacked layouts) =================
# F7 narrow: outcome pattern (top) + SPL spread (bottom)
fig, axes = plt.subplots(2, 1, figsize=(3.5, 5.6), gridspec_kw={"height_ratios": [1.15, 1]})
ax = axes[0]
for hi, (hlab, hv) in enumerate([("Habitat solved", True), ("Habitat failed", False)]):
    ks = [k for k in keys if ref[k]["success"] == hv]; bottom = 0
    for j in range(K, -1, -1):
        n = sum(1 for k in ks if sum(r[k]["success"] for r in runs) == j)
        ax.bar(hi, n, 0.6, bottom=bottom, color=plt.cm.RdYlGn(j / K), edgecolor="white")
        if n >= 12: ax.text(hi, bottom + n / 2, f"{j}/{K}: {n}", ha="center", va="center", fontsize=6.5)
        elif n > 0: ax.text(hi + 0.33, bottom + n / 2, f"{j}/{K}: {n}", ha="left", va="center", fontsize=6.5)
        bottom += n
    zero = [f"{j}/{K}" for j in range(K, -1, -1) if not any(sum(r[k]["success"] for r in runs) == j for k in ks)]
    ax.text(hi, bottom + 2, f"n = {len(ks)}" + (f" ({', '.join(zero)}: 0)" if zero else ""), ha="center", fontsize=6.5)
ax.set_xticks([0, 1]); ax.set_xticklabels(["Habitat solved", "Habitat failed"], fontsize=7.5); ax.set_ylabel("episodes", fontsize=7.5); ax.tick_params(labelsize=6.5); ax.set_ylim(0, 175); ax.set_xlim(-0.5, 1.9)
ax.set_title(f"Gazebo C2 successes out of {K} repeats\n(identical outcome in all {K}: {100*ident/len(keys):.0f} % of episodes)", fontsize=7.5)
ax = axes[1]; ax.scatter(means, sds, s=8, color="#264653", alpha=0.7, edgecolor="none"); ax.set_xlabel("mean Gazebo SPL over repeats (%)", fontsize=7.5); ax.set_ylabel("SPL sd across repeats (points)", fontsize=7.5); ax.tick_params(labelsize=6.5); ax.grid(alpha=0.3)
ax.set_title(f"per-episode SPL spread (mean sd {st.mean(sds):.1f} points)", fontsize=7.5)
fig.tight_layout(); fig.savefig(f"{OUT}/fig7_repeatability_col.png", dpi=165); fig.savefig(f"{OUT}/fig7_repeatability_col.pdf"); print("fig7_col")

# F10 narrow: three metrics stacked
if os.path.exists("data/gazebo/subset_col3.json"):
    fig, axes = plt.subplots(3, 1, figsize=(3.5, 6.2), sharex=True)
    for ax, (metric, f, lab) in zip(axes, [("SR", lambda v: 100 * st.mean(x["success"] for x in v), "success rate (%)"), ("contacts", lambda v: st.mean(x["collisions"] for x in v), "contacts / episode"), ("blocked", lambda v: st.mean(x["blocked"] for x in v), "blocked forwards / episode")]):
        vals = [[f(list(r.values())) for r in rs] for _, rs in variants]
        ax.bar(range(len(variants)), [st.mean(v) for v in vals], 0.6, yerr=[st.stdev(v) if len(v) > 1 else 0 for v in vals], capsize=3, color=["#2a9d8f", "#8ab17d", "#e76f51"][:len(variants)])
        for i, v in enumerate(vals): ax.scatter([i] * len(v), v, color="black", s=8, zorder=3)
        if metric == "SR": hab = 100 * st.mean(ref[k]["success"] for k in ck if k in ref); ax.axhline(hab, ls="--", color="#264653", lw=1); ax.text(len(variants) - 0.55, hab + 2, "Habitat C0", fontsize=6.5, ha="right", color="#264653")
        ax.set_ylabel(lab, fontsize=7.5); ax.tick_params(labelsize=6.5); ax.grid(axis="y", alpha=0.3)
    axes[-1].set_xticks(range(len(variants))); axes[-1].set_xticklabels([n for n, _ in variants], fontsize=6.8)
    fig.tight_layout(); fig.savefig(f"{OUT}/fig10_collision_col.png", dpi=165); fig.savefig(f"{OUT}/fig10_collision_col.pdf"); print("fig10_col")

# F11 narrow: three panels stacked
fig, axes = plt.subplots(3, 1, figsize=(3.5, 6.4))
ax = axes[0]; ax.boxplot([ex[k] for k in labs], showfliers=False); ax.set_xticklabels(labs, fontsize=6.5); ax.set_ylabel("execution time (s)", fontsize=7.5); ax.tick_params(labelsize=6.5); ax.set_title("executor, per action", fontsize=7.5)
ax = axes[1]; ax.hist([min(p, 15) for p in perc], bins=40, color="#2a9d8f"); ax.set_yscale("log"); ax.set_xlabel("perception wait after the action (s)", fontsize=7.5); ax.set_ylabel("steps", fontsize=7.5); ax.tick_params(labelsize=6.5); ax.set_title(f"median {st.median(perc):.2f} s, p99 {sorted(perc)[int(0.99*len(perc))]:.1f} s, at cap: {sum(1 for p in perc if p >= 14.9)}", fontsize=7.5)
ax = axes[2]; ax.hist([min(p, 10) for p in plan], bins=40, color="#264653"); ax.set_yscale("log"); ax.set_xlabel("wait for the planner's next action (s)", fontsize=7.5); ax.set_ylabel("steps", fontsize=7.5); ax.tick_params(labelsize=6.5); ax.set_title(f"median {st.median(plan):.2f} s, p99 {sorted(plan)[int(0.99*len(plan))]:.1f} s", fontsize=7.5)
fig.tight_layout(); fig.savefig(f"{OUT}/fig11_timing_col.png", dpi=165); fig.savefig(f"{OUT}/fig11_timing_col.pdf"); print("fig11_col")

# F9 narrow
fig, ax = plt.subplots(figsize=(3.5, 4.4)); x = range(len(conds))
for ci, (name, rows) in enumerate(conds):
    bottom = 0; n = len(rows)
    for c in CLASSES:
        v = 100 * sum(1 for r in rows.values() if r["cls"] == c) / n
        ax.bar(ci, v, 0.7, bottom=bottom, color=CLS_COL[c], edgecolor="white", label=CLASS_LABEL[c] if ci == 0 else None)
        if v >= 6: ax.text(ci, bottom + v / 2, f"{v:.0f}", ha="center", va="center", fontsize=6.5, color="white" if c in ("success", "step_budget") else "black")
        bottom += v
    w = sum(1 for r in rows.values() if r["wedge"])
    if any(r["blocked"] is not None for r in rows.values()): ax.text(ci, 101.5, f"{w}", ha="center", fontsize=6.0, color="#7f0000")
SHORT = {"Habitat C0": "C0", "Gazebo C3 slam": "C3", "Gazebo contact-abort": "contact-abort"}
ax.set_xticks(list(x)); ax.set_xticklabels([SHORT.get(n, n.replace("Gazebo C2 exposure-matched ", "exposure ").replace("Gazebo C2 render swap r1", "C2-hr").replace("Gazebo C2 one obs/step ", "C2-ps ").replace("Gazebo C2 ", "C2 ")) for n, _ in conds], fontsize=6.8, rotation=40, ha="right"); ax.set_ylabel("% of episodes", fontsize=7.5); ax.set_ylim(0, 108); ax.tick_params(labelsize=6.5)
ax.legend(fontsize=6.3, loc="upper center", bbox_to_anchor=(0.5, -0.27), ncol=2, frameon=False)
fig.tight_layout(); fig.savefig(f"{OUT}/fig9_taxonomy_col.png", dpi=165); fig.savefig(f"{OUT}/fig9_taxonomy_col.pdf"); print("fig9_col")
