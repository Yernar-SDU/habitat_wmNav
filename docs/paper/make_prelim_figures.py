#!/usr/bin/env python
"""Preliminary paper figures from the data available so far (run with the apexnav env python: has matplotlib).
   Outputs docs/paper/figures/*.png (+ .pdf). Re-run whenever runs complete; every figure states its data source."""
import json, os, sys, glob, statistics as st, random
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
def suptitle(fig, *a, **k):
    return None if os.environ.get("NOTITLE") else fig.suptitle(*a, **k)

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); os.chdir(ROOT)
sys.path.insert(0, "gazebo_track/analysis"); from aggregate import load; from parse_apexnav_record import parse; from paper_tables import APEX
OUT = os.environ.get("FIGDIR", "docs/paper/figures"); os.makedirs(OUT, exist_ok=True)
PRINT = bool(os.environ.get("PRINT")); SFX = "_print" if PRINT else ""; NOTITLE = bool(os.environ.get("NOTITLE"))
CAT_NAME = {"tv_monitor": "TV"}   # display name of an HM3D category where it is not a plain word

def boot_ci(vals, n=2000, seed=0):
    r = random.Random(seed); m = [st.mean(r.choices(vals, k=len(vals))) for _ in range(n)]; m.sort()
    return m[int(0.025 * n)], m[int(0.975 * n)]

# ---------- Fig A: scene 00861, per-episode outcome matrix + SR/SPL bars across executor conditions
order = {o["task_no"]: o["index"] for o in json.load(open("data/gazebo/episodes/GLAQ4DNUx5U.habitat_order.json"))}
hab = {order[r["task_no"]]: r for r in parse(f"{APEX}/c0_GLAQ4DNUx5U/record.txt") if r["task_no"] in order}
runs = [("Habitat C0", None), ("Gazebo, contact-abort executor", "logs/gz/c2_gt_00861"),
        ("Gazebo, final executor", "logs/gz/c2p_gt_00861"), ("Gazebo, final executor (repeat)", "logs/gz/c2p_rep2_gt_00861")]
idxs = sorted(hab)
mat = []; srs = []; spls = []
for name, d in runs:
    if d is None:
        rows = {i: hab[i] for i in idxs}
    else:
        rows = {int(r["index"]): r for r in load(d) if r["_valid"]}
    mat.append([1 if rows[i]["success"] else 0 for i in idxs if i in rows])
    s = [1.0 if rows[i]["success"] else 0.0 for i in idxs if i in rows]; p = [float(rows[i]["spl"]) for i in idxs if i in rows]
    srs.append((100 * st.mean(s), [100 * v for v in boot_ci(s)])); spls.append((100 * st.mean(p), [100 * v for v in boot_ci(p)]))
fig, axes = plt.subplots(1, 2, figsize=(7.1, 2.6) if PRINT else (11, 3.6), gridspec_kw={"width_ratios": [2.2, 1]})
ax = axes[0]; ax.imshow(mat, cmap="RdYlGn", aspect="auto", vmin=0, vmax=1)
ax.set_yticks(range(len(runs))); ax.set_yticklabels([n for n, _ in runs], fontsize=6.5 if PRINT else 8); ax.set_xticks(range(len(idxs))); ax.set_xticklabels(idxs, fontsize=5.5 if PRINT else 6)
ax.set_xlabel("episode index (scene 00861, 28 episodes)", fontsize=7); ax.set_title("per-episode success (green) / failure (red)", fontsize=8)
ax = axes[1]; x = range(len(runs)); w = 0.38
ax.bar([i - w / 2 for i in x], [v for v, _ in srs], w, yerr=[[v - c[0] for v, c in srs], [c[1] - v for v, c in srs]], label="SR", color="#2a9d8f", capsize=2)
ax.bar([i + w / 2 for i in x], [v for v, _ in spls], w, yerr=[[v - c[0] for v, c in spls], [c[1] - v for v, c in spls]], label="SPL", color="#e9c46a", capsize=2)
ax.set_xticks(list(x)); ax.set_xticklabels(["C0", "contact-\nabort", "final", "final\nrepeat"], fontsize=6.5); ax.set_ylim(0, 118); ax.legend(fontsize=6.5, ncol=2, loc="upper center", frameon=False, borderaxespad=0.1); ax.set_title("SR, SPL (95 % CI)", fontsize=8); ax.tick_params(axis="y", labelsize=6.5)
suptitle(fig, ("" if os.environ.get("NOTITLE") else "PRELIMINARY — ") + f"ApexNav, HM3D scene 00861: executor semantics decide the Habitat→Gazebo gap", fontsize=9)
fig.tight_layout(w_pad=1.5); fig.savefig(f"{OUT}/figA_00861_outcomes{SFX}.png", dpi=160); fig.savefig(f"{OUT}/figA_00861_outcomes{SFX}.pdf"); print("figA written")

# ---------- Fig B: frozen subset, per-category SR Habitat vs Gazebo (paired episodes so far)
sys.path.insert(0, "gazebo_track/analysis"); from pair_subset import hab_rows
sub = json.load(open("data/gazebo/subset200.json")); per_scene = {}
for e in sub["episodes"]: per_scene.setdefault(e["scene_id"], []).append(e)
habs = hab_rows(f"{APEX}/c0_subset200/record.txt")
for r in habs:
    lst = per_scene.get(r["scene_id"], []); k = int(r["episode_id"]); r["index"] = int(lst[k]["index"]) if 0 <= k < len(lst) else None
gz_runs = sorted(d for d in glob.glob("logs/gz/c2p_subset200_r*") if os.path.isdir(d))
gz = {}
for d in gz_runs:
    for r in load(d):
        if r["_valid"]: gz.setdefault((r["_scene"], int(r["index"])), []).append(r)
pairs = [(h, gz[(h["scene_id"], h["index"])]) for h in habs if h["index"] is not None and (h["scene_id"], h["index"]) in gz]
if pairs:
    cats = sorted({h["category"] for h, _ in pairs})
    fig, ax = plt.subplots(figsize=(7.1, 2.8) if PRINT else (7, 3.4)); x = range(len(cats)); w = 0.38
    hs = [100 * st.mean(h["success"] for h, g in pairs if h["category"] == c) for c in cats]
    gs = [100 * st.mean(st.mean(r["success"] for r in g) for h, g in pairs if h["category"] == c) for c in cats]
    ns = [sum(1 for h, g in pairs if h["category"] == c) for c in cats]
    ps = {}
    for d in sorted(d for d in glob.glob("logs/gz/c2s_subset200_r*") if os.path.isdir(d)):
        for r in load(d):
            if r["_valid"]: ps.setdefault((r["_scene"], int(r["index"])), []).append(r)
    w = 0.27; pss = [100 * st.mean(st.mean(r["success"] for r in ps[(h["scene_id"], h["index"])]) for h, g in pairs if h["category"] == c and (h["scene_id"], h["index"]) in ps) for c in cats]
    ax.bar([i - w for i in x], hs, w, label="Habitat C0", color="#264653"); ax.bar(list(x), gs, w, label=("Gazebo C2 (mean of %d repeats)" % len(gz_runs)) if len(gz_runs) > 1 else "Gazebo C2", color="#e76f51")
    ax.bar([i + w for i in x], pss, w, label="Gazebo C2-ps, one observation per action (mean of 3)", color="#2a9d8f")
    ax.set_xticks(list(x)); ax.set_xticklabels([f"{CAT_NAME.get(c, c)}\n(n = {n})" for c, n in zip(cats, ns)], fontsize=7); ax.set_ylabel("SR (%)", fontsize=7.5); ax.set_ylim(0, 118); ax.legend(fontsize=6.5, ncol=3, loc="upper center", frameon=False); ax.tick_params(axis="y", labelsize=6.5)
    ax.set_title("" if NOTITLE else f"PRELIMINARY — frozen HM3D subset, {len(pairs)} paired episodes", fontsize=9)
    fig.tight_layout(); fig.savefig(f"{OUT}/figB_subset_per_category{SFX}.png", dpi=160); fig.savefig(f"{OUT}/figB_subset_per_category{SFX}.pdf"); print(f"figB written ({len(pairs)} pairs)")
