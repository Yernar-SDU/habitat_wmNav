#!/usr/bin/env python
"""Fig. 3 — executor phenomena: (a) contact-abort wedge (scene 00861 ep 4: frame, trajectory, action strip), (b) ride-up of the
hovering body without attitude/height hold (numbers from the wall test), (c) floor following: blocked forwards before/after
(+ stairs frame), (d) the final executor contract. Data: logs/gz/c2_gt_00861 (frames + evaluator.log), logs/gz/floortest*,
invalid_v1_lookahead records, SETUP_NOTES.md (superseded first-attempt counts and wall-test numbers).
   ~/miniconda3/envs/apexnav/bin/python docs/paper/make_fig_executor.py"""
import json, os, re, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
def suptitle(fig, *a, **k):
    return None if os.environ.get("NOTITLE") else fig.suptitle(*a, **k)

from matplotlib.patches import Rectangle, FancyBboxPatch, FancyArrowPatch, Polygon
import matplotlib.image as mpimg, matplotlib.transforms as mtr
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); os.chdir(ROOT)
OUT = os.environ.get("FIGDIR", "docs/paper/figures"); os.makedirs(OUT, exist_ok=True)
EP = "logs/gz/c2_gt_00861/00861-GLAQ4DNUx5U"; KEY = "004_id0_plant"

# ---- data for (a)
rec = json.load(open(f"{EP}/ep_{KEY}.json")); acts = rec["actions"]
lines = open(f"{EP}/evaluator.log").read().splitlines()
end = [i for i, l in enumerate(lines) if f"ep {KEY}" in l and "success=" in l][-1]
start = max(i for i, l in enumerate(lines[:end]) if ("success=" in l and " ep " in l) or "episodes (filter" in l or "skipping" in l)
trace = [(int(m.group(1)), float(m.group(2)), float(m.group(3))) for l in lines[start + 1:end] for m in [re.search(r"step\s+(\d+) .*pos=\(([-\d.]+),([-\d.]+)\)", l)] if m]
NAMES = {0: "stop", 1: "forward", 2: "turn L", 3: "turn R", 4: "look down", 5: "look up"}   # evaluator action ids (executor.py NAMES)
COL = {1: "#2a9d8f", 2: "#8ecae6", 3: "#219ebc", 4: "#cdb4db", 5: "#cdb4db", 0: "#000000"}

fig = plt.figure(figsize=(12.5, 9.6)); G = fig.add_gridspec(2, 2, height_ratios=[1.15, 1], hspace=0.42, wspace=0.18)

# (a) wedge --------------------------------------------------------------------------------------
ga = G[0, 0].subgridspec(2, 2, height_ratios=[4, 1], width_ratios=[1.5, 1], hspace=0.12, wspace=0.12)
ax = fig.add_subplot(ga[0, 0]); ax.imshow(mpimg.imread(f"{EP}/frames_{KEY}/step_101.png")); ax.axis("off"); ax_img = ax
ax.text(0.01, 0.02, "camera at the wedge: free space ahead; the body\nrests 1–2 cm against the window wall to its right", transform=ax.transAxes, fontsize=7.2, color="white",
        bbox=dict(fc="black", alpha=0.55, lw=0), va="bottom")
ax = fig.add_subplot(ga[0, 1]); ax_traj = ax; xs = [t[1] for t in trace]; ys = [t[2] for t in trace]
ax.plot(xs, ys, "-", color="#555555", lw=1.2); ax.plot(xs, ys, ".", color="#555555", ms=4)
ax.plot(xs[0], ys[0], "o", color="#2a9d8f", ms=7); ax.plot(xs[-1], ys[-1], "x", color="#d62828", ms=11, mew=2.5)
ax.annotate("start", (xs[0], ys[0]), xytext=(-6, 8), textcoords="offset points", fontsize=7, color="#2a9d8f")
ax.annotate("wedge, steps 56–111:\n25 blocked forwards\n26 contacts", (xs[-1], ys[-1]), xytext=(8, -4), textcoords="offset points", fontsize=7, color="#d62828", va="top")
ax.set_xlim(min(xs) - 0.4, max(xs) + 0.4); ax.set_ylim(min(ys) - 0.9, max(ys) + 0.4)
ax.set_xlabel("x (m)", fontsize=8); ax.set_ylabel("y (m)", fontsize=8, labelpad=1); ax.tick_params(labelsize=7); ax.grid(alpha=0.3)
ax.text(0.03, 0.97, "GT trajectory\n(path 4.4 m)", transform=ax.transAxes, fontsize=7.5, va="top")
ax = fig.add_subplot(ga[1, :])
for i, a in enumerate(acts):
    blocked = a[0] == 1 and a[1] < 0.05
    ax.add_patch(Rectangle((i, 0), 1, 1, fc="#d62828" if blocked else COL.get(a[0], "#999999"), ec="none"))
ax.set_xlim(0, len(acts)); ax.set_ylim(0, 1); ax.set_yticks([]); ax.set_xlabel("step", fontsize=8); ax.tick_params(labelsize=7)
for k, c, lbl in [(1, "#2a9d8f", "forward (executed)"), (2, "#8ecae6", "turn"), (4, "#cdb4db", "look"), (None, "#d62828", "forward blocked (aborted on contact)")]:
    ax.plot([], [], "s", color=c, label=lbl)
ax.legend(fontsize=6.5, ncol=1, loc="upper right", bbox_to_anchor=(1.0, -0.62), frameon=False, handletextpad=0.4)
ax.text(0.0, -0.72, "action sequence: after one grazing\ncontact at step 57, every forward\nin every heading is vetoed", transform=ax.transAxes, fontsize=7.6, va="top", ha="left")

# (b) ride-up ----------------------------------------------------------------------------------------
ax = fig.add_subplot(G[0, 1]); ax.set_xlim(0, 10); ax.set_ylim(-0.8, 6.6); ax.axis("off")
ax.set_title("(b) progress-based blocking alone: the body rides up the wall", fontsize=9.5, loc="left", fontweight="bold")
def wall(x0): ax.add_patch(Rectangle((x0, 0.3), 0.35, 4.6, fc="#999999", ec="none")); ax.plot([0.2, x0 + 0.35], [0.3, 0.3], color="#555555", lw=2)
def body(cx, base, pitch_deg, color, alpha=1.0):
    r = Rectangle((cx - 0.36, base), 0.72, 1.56, fc=color, ec="#333333", lw=1, alpha=alpha)
    t = mtr.Affine2D().rotate_deg_around(cx, base, -pitch_deg) + ax.transData; r.set_transform(t); ax.add_patch(r)
def body2(front_x, base, pitch_deg, color, alpha=1.0):   # body of width 0.72, height 1.56, pitching forward about its front-bottom edge at the wall
    r = Rectangle((front_x - 0.72, base), 0.72, 1.56, fc=color, ec="#333333", lw=1, alpha=alpha)
    r.set_transform(mtr.Affine2D().rotate_deg_around(front_x, base, -pitch_deg) + ax.transData); ax.add_patch(r)
wall(4.2); body2(4.2, 0.3, 3, "#f4a261", 0.3); body2(4.2, 0.3, 40, "#f4a261", 0.55); body2(4.2, 0.3, 76, "#e76f51")
ax.annotate("", xy=(3.3, 0.9), xytext=(1.2, 0.9), arrowprops=dict(arrowstyle="-|>", lw=1.6, color="#333333")); ax.text(0.3, 1.1, "0.5 m/s forcing,\nno attitude /\nheight hold", fontsize=7.3, va="bottom")
ax.text(0.2, 6.5, "head-on wall test, zero-gravity body:\n18 blocked pushes → pitch 3° → 76°,\nz +0.55 m. Doorway replay: climbed\nonto the toilet bowl (pitch 28°, z +0.15 m).", fontsize=7.6, va="top")
wall(9.3); body2(9.3, 0.3, 2, "#2a9d8f")
ax.annotate("", xy=(8.45, 0.9), xytext=(6.5, 0.9), arrowprops=dict(arrowstyle="-|>", lw=1.6, color="#333333"))
ax.text(6.0, 6.5, "with roll/pitch/height hold and\nreturn to the pre-action pose:\npitch ≤ 3.5°, z within 1.2 cm,\nresidual ≤ 4 mm / 0.5° per push.", fontsize=7.6, va="top")
ax.text(5.0, -0.7, "Habitat's agent is an upright cylinder on a navmesh: neither effect can occur there.", fontsize=7.3, style="italic", ha="center", va="bottom")

# (c) floor following ----------------------------------------------------------------------------------------
gc = G[1, 0].subgridspec(1, 2, width_ratios=[1.5, 1], wspace=0.08)
ax = fig.add_subplot(gc[0, 0]); ax.set_title("(c) height following: blocked forwards per episode\n(raised bathroom floors +0.05…0.12 m, stairs; first tier from the run log)", fontsize=8.6, loc="left", fontweight="bold")
tiers = [("fixed spawn\nheight", {"00800 ep 10": 27, "00800 ep 15": 29, "00802 ep 3": 41}), ("navmesh height\nunder body\n+0.25 m ahead", {"00800 ep 10": 0, "00800 ep 15": 1, "00802 ep 3": 0, "00800 ep 9": 7, "00800 ep 14": 27}),
         ("final: +0.45 m\nahead, lift ≤ 0.3 m\nper action", {"00800 ep 9": 0, "00800 ep 14": 0, "00800 ep 15": 14, "00802 ep 3": 0})]
eps = ["00800 ep 9", "00800 ep 10", "00800 ep 14", "00800 ep 15", "00802 ep 3"]; w = 0.26; cols = ["#d62828", "#f4a261", "#2a9d8f"]
for ti, (name, d) in enumerate(tiers):
    for ei, e in enumerate(eps):
        if e in d: ax.bar(ei + (ti - 1) * w, d[e], w, color=cols[ti], label=name if ei == [k for k in range(len(eps)) if eps[k] in d][0] else None)
ax.set_xticks(range(len(eps))); ax.set_xticklabels([e.replace(" ep ", "\nep ") for e in eps], fontsize=7.5); ax.set_ylabel("blocked forwards per episode", fontsize=8); ax.tick_params(labelsize=7)
ax.set_ylim(0, 60); ax.legend(fontsize=6.6, title="executor height reference", title_fontsize=7, ncol=1, loc="upper left", frameon=False); ax.grid(axis="y", alpha=0.3)
ax = fig.add_subplot(gc[0, 1]); ax.imshow(mpimg.imread("logs/gz/floortest/00800-TEEsavR23oF/frames_010_id3_tv_monitor/step_161.png")); ax.axis("off")
ax.text(0.5, -0.04, "final executor, 00800 ep 10:\nthe body followed the navmesh up\na staircase (Δz 0.69 m, 0 contacts)", transform=ax.transAxes, fontsize=7.6, ha="center", va="top")

# (d) contract ----------------------------------------------------------------------------------------
ax = fig.add_subplot(G[1, 1]); ax.set_xlim(0, 10); ax.set_ylim(0, 10); ax.axis("off")
ax.set_title("(d) the executor contract used for C2/C3", fontsize=9.5, loc="left", fontweight="bold")
def node(x, y, w, h, text, fc="#ffffff", fs=7.6):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.25,rounding_size=0.5", fc=fc, ec="#333333", lw=0.9)); ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs)
def arr(p, q, text="", dx=0.15): ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=10, lw=1, color="#333333", shrinkA=1, shrinkB=1)); ax.text((p[0] + q[0]) / 2 + dx, (p[1] + q[1]) / 2, text, fontsize=7, va="center")
node(0.4, 8.2, 9.2, 1.4, "before every action: reference height = highest navmesh floor under the body and 0.25 m and 0.45 m ahead,\nlift capped at 0.3 m per action; hold roll and pitch at zero and the body at the reference height; settle", fc="#e8f1fa")
arr((5, 8.2), (5, 7.5))
node(0.4, 6.1, 9.2, 1.4, "forward: drive 0.25 m at 0.5 m/s under the hold (turns of 30° and looks of ±30° alike)", fc="#ffffff")
arr((5, 6.1), (5, 5.4))
node(1.9, 4.0, 6.2, 1.4, "contact reported  ∧  progress < 5 mm in 0.15 s ?", fc="#fff2cc")
arr((1.9, 4.7), (0.9, 3.4), ""); arr((8.1, 4.7), (9.1, 3.4), "")
node(0.2, 1.7, 4.4, 1.7, "Blocked: holonomic drive back to the\npre-action (x, y, yaw) within 0.8 s;\ncount blocked forward, report 0 m\n(Habitat: a blocked move changes nothing)", fc="#fbe3e3", fs=7)
node(5.4, 1.7, 4.4, 1.7, "Executed: report the achieved distance\n(a partial move at a wall counts as executed);\ngrazing contacts allowed, counted", fc="#e3f5e9", fs=7)
ax.text(1.05, 4.15, "yes", fontsize=7.5, fontweight="bold"); ax.text(8.55, 4.15, "no", fontsize=7.5, fontweight="bold")
node(0.4, 0.1, 9.2, 1.1, "wait for the post-action perception result (≤ 15 s, counted) → planner → next action", fc="#f3f3f3", fs=7.4)
arr((2.4, 1.7), (3.5, 1.2), ""); arr((7.6, 1.7), (6.5, 1.2), "")
pos = ax_img.get_position(); fig.text(pos.x0, max(pos.y1, ax_traj.get_position().y1) + 0.008, "(a) contact-abort wedge — scene 00861, ep 4, step 101", fontsize=9.5, fontweight="bold", va="bottom")
suptitle(fig, "Fig. 3 — Why the executor is a variable: three phenomena of grounding discrete actions in a physical body, and the contract that removes them", fontsize=10, y=0.995)
fig.savefig(f"{OUT}/fig3_executor.png", dpi=165, bbox_inches="tight"); fig.savefig(f"{OUT}/fig3_executor.pdf", bbox_inches="tight"); print("fig3 written;", len(trace), "trace points,", len(acts), "actions")
