#!/usr/bin/env python
"""Print-size versions of the paper figures (3.45 in for one column, 7.1 in for two; 5–8 pt type) so they are placed at
scale ≈ 1 in the IEEEtran manuscript. Writes <stem>_print.pdf/png next to the drafting versions; build_tex.py prefers *_print.pdf when present.
   FIGDIR=docs/paper/latex/figures ~/miniconda3/envs/apexnav/bin/python docs/paper/make_print_figures.py"""
import glob, json, math, os, re, statistics as st, sys, numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt, matplotlib.image as mpimg, matplotlib.transforms as mtr
from matplotlib.patches import Rectangle, FancyBboxPatch, FancyArrowPatch, Circle
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); os.chdir(ROOT)
OUT = os.environ.get("FIGDIR", "docs/paper/latex/figures"); os.makedirs(OUT, exist_ok=True)
plt.rcParams.update({"font.size": 7.5, "axes.titlesize": 8, "axes.labelsize": 7.5, "xtick.labelsize": 6.8, "ytick.labelsize": 6.8, "legend.fontsize": 6.8, "font.family": "DejaVu Sans"})
W = 7.1   # text width in inches (IEEEtran journal 7.16)
def save(fig, stem): fig.savefig(f"{OUT}/{stem}_print.pdf", bbox_inches="tight", pad_inches=0.02); fig.savefig(f"{OUT}/{stem}_print.png", dpi=200, bbox_inches="tight", pad_inches=0.02); plt.close(fig); print(stem + "_print")

# ============================ Fig. 1 — overview ============================
def fig1():
    """overview, one column: the Habitat world and the node in Habitat's role (top), the agent and perception servers held fixed
    (centre), the Gazebo counterparts (bottom); the Gazebo box shows both bodies (chase-camera crops from docs/presentation/img,
    the frames of docs/paper/videos/physics_final.mp4 and physics_tb4_chair.mp4). Data units are inches."""
    from PIL import Image, ImageEnhance
    FW, FH = 3.45, 3.4
    fig = plt.figure(figsize=(FW, FH)); ax = fig.add_axes([0, 0, 1, 1]); ax.axis("off"); ax.set_xlim(0, FW); ax.set_ylim(0, FH)
    C = dict(hab="#cfe3f3", gz="#d9ead3", shared="#fff2cc", grey="#f0f0f0")
    LH, X0, X1 = 0.095, 0.2, 3.43   # body line spacing; left and right edge of the boxes (the strip left of X0 names the groups)
    def box(x, top, w, title, lines=(), fc="#ffffff", ls=5.6, tf=6.1, h=None):
        y1 = top - 0.06 - 0.088 * (title.count("\n") + 1)          # top of the first body line
        h = h or top - y1 + LH * len(lines) + 0.025
        ax.add_patch(FancyBboxPatch((x, top - h), w, h, boxstyle="round,pad=0,rounding_size=0.05", fc=fc, ec="#333333", lw=0.7))
        ax.text(x + w / 2, top - 0.035, title, ha="center", va="top", fontsize=tf, fontweight="bold", linespacing=1.05)
        for k, l in enumerate(lines): ax.text(x + 0.07, y1 - LH * k, l, ha="left", va="top", fontsize=ls)
        return top - h
    def arrow(p, q, ls="-", color="#333333"): ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=6, lw=0.7, ls=ls, color=color, shrinkA=0, shrinkB=0))
    lab = dict(fontsize=5.4, linespacing=1.15, color="#1f4e79", va="center")
    def pair(x, top, bot, left, right, left_down=True):
        """two arrows between stacked boxes, labelled on their outer sides: observations (left arrow), planner output (right,
        italic when it is the same topics in every condition)"""
        a, b = ((x, top), (x, bot)) if left_down else ((x, bot), (x, top)); arrow(a, b); arrow((x + 0.08, b[1]), (x + 0.08, a[1]))
        ym = (top + bot) / 2; ax.text(x - 0.05, ym, left, ha="right", **lab)
        ax.text(x + 0.13, ym, right, ha="left", style="italic" if right.startswith("same planner") else "normal", **lab)
    y = FH - 0.02
    # top: Habitat world, then the node in Habitat's role
    b1 = box(X0, y, X1 - X0, "Habitat-Sim (C0, C1, H-ROS)", ["kinematic cylinder on navmesh; 0.25 m teleports, 30° turns", "sliding off (C0) / on (C1); noiseless GPS + compass"], C["hab"])
    t2 = b1 - 0.09; xm = X0 + (X1 - X0) / 2
    arrow((X0 + 0.79, b1), (X0 + 0.79, t2)); arrow((xm + 0.04 + 0.79, b1), (xm + 0.04 + 0.79, t2))
    b2 = box(X0, t2, xm - 0.04 - X0, "ApexNav eval. script (C0, C1)", ["steps Habitat-Sim, queries the", "perception servers once per step"], C["hab"])
    box(xm + 0.04, t2, X1 - xm - 0.04, "Habitat ROS server (H-ROS)", ["ours: the bridge's topics from", "Habitat-Sim, for any agent"], C["hab"])
    t3 = b2 - 0.22
    pair(1.27, b2, t3, "RGB-D, pose, detections,\nITM scores: once per step", "action, state\nhandshake")
    pair(2.66, b2, t3, "same topics\nas in Gazebo", "same planner\ntopics")
    # centre: held fixed
    b3 = box(X0, t3, X1 - X0, "Shared in both worlds", ["agent process, unmodified: ApexNav, VLFM or ASCENT", "perception servers: G-DINO, YOLOv7, MobileSAM, BLIP-2",
             "ASCENT only: Qwen2.5-7B (4-bit), RAM++, D-FINE", "36 HM3D v0.2 scenes, frozen 200-episode subset"], C["shared"])
    # bottom: the node in Habitat's role, then the Gazebo world
    t4 = b3 - 0.27; xg = 2.47
    pair(1.30, b3, t4, "RGB-D, pose, goal\n→ agent's ROS perception\n(4 Hz or 1 per action)", "same planner topics", left_down=False)
    b4 = box(X0, t4, xg - 0.34 - X0, "Bridge + evaluator (ours)", ["sensors → Habitat conventions", "executor (Section 4), geodesic", "success, SPL, validity counters",
             "frames at 4 Hz (C2) or 1 per action", "cliff and turn guards (C4-ps)"], C["gz"])
    box(xg, t4, X1 - xg, "Geodesic service\n(host)", ["habitat-sim", "PathFinder,", "Habitat's success", "metric"], C["grey"], h=t4 - b4)
    ym = (t4 + b4) / 2; arrow((xg - 0.34, ym - 0.05), (xg, ym - 0.05), ls=":", color="#666666")
    ax.text(xg - 0.17, ym, "geodesic\nqueries", ha="center", va="bottom", fontsize=5.0, linespacing=1.1, color="#666666")
    t5 = b4 - 0.09
    arrow((X0 + 0.9, t5), (X0 + 0.9, b4))
    b5 = box(X0, t5, X1 - X0, "Gazebo Harmonic (C2–C4-ps)", ["HM3D scan →", "static world"], C["gz"], h=0.148 + 0.39 + 0.035)
    ty = t5 - 0.148 - 0.39
    for x0, f, cap in ((1.16, "thumb_cylinder", "zero-gravity cylinder\n(C2, C2-ps, C3)"), (2.48, "thumb_turtlebot", "TurtleBot 4\n(C4-ps)")):
        im = ImageEnhance.Brightness(Image.open(f"docs/paper/figures/{f}.png").convert("RGB")).enhance(1.3); iw, ih = im.size
        h = 0.39; w = h * iw / ih
        ax.imshow(np.asarray(im), extent=(x0, x0 + w, ty, ty + h), aspect="auto", zorder=3, interpolation="lanczos")
        ax.add_patch(Rectangle((x0, ty), w, h, fill=False, ec="#555555", lw=0.5, zorder=4))
        ax.text(x0 + w + 0.05, ty + h / 2, cap, ha="left", va="center", fontsize=5.0, linespacing=1.15, color="#222222")
    # the group strip
    for top, bot, name, col in ((y, b2, "Habitat side", "#1f4e79"), (t3, b3, "held fixed", "#7f6000"), (t4, b5, "Gazebo side", "#2d6a2d")):
        ax.plot([0.15, 0.13, 0.13, 0.15], [top - 0.01, top - 0.01, bot + 0.01, bot + 0.01], color=col, lw=0.7, solid_capstyle="butt")
        ax.text(0.075, (top + bot) / 2, name, rotation=90, ha="center", va="center", fontsize=5.8, fontweight="bold", color=col)
    fig.set_size_inches(FW, FH - b5 + 0.01); ax.set_xlim(0, FW); ax.set_ylim(b5 - 0.01, FH)   # crop to the drawing, 1 unit = 1 in
    save(fig, "fig1_overview")

# ============================ Fig. 3 — executor ============================
def fig3():
    """one column: (a) the contact-abort wedge and (b) the raised-floor test side by side, (c) the executor contract below"""
    EP = "logs/gz/c2_gt_00861/00861-GLAQ4DNUx5U"; KEY = "004_id0_plant"; rec = json.load(open(f"{EP}/ep_{KEY}.json")); acts = rec["actions"]
    FW, FH = 3.45, 3.0
    fig = plt.figure(figsize=(FW, FH))
    def at(x, y, w, h): return fig.add_axes([x / FW, y / FH, w / FW, h / FH])   # axes placed in inches from the lower left
    TT = dict(loc="left", fontsize=7.0, fontweight="bold", pad=3)
    # (a) contact-abort wedge: frame + action strip
    PW = 1.56; PH = PW * 0.75; ytop = FH - 0.16
    ax = at(0.03, ytop - PH, PW, PH); ax.imshow(mpimg.imread(f"{EP}/frames_{KEY}/step_101.png")); ax.axis("off")
    ax.set_title("(a) contact-abort: a wedge", **TT)
    ax.text(0.02, 0.03, "step 101: free space ahead;\nbody 1–2 cm from the wall;\n25 blocked forwards, 26 contacts", transform=ax.transAxes, fontsize=5.6, color="white", bbox=dict(fc="black", alpha=0.55, lw=0, pad=1.2), va="bottom")
    ys = ytop - PH - 0.30; ax = at(0.03, ys, PW, 0.13); COL = {1: "#2a9d8f", 2: "#8ecae6", 3: "#8ecae6", 4: "#b388c9", 5: "#b388c9", 0: "#000000"}
    for i, a in enumerate(acts): ax.add_patch(Rectangle((i, 0), 1, 1, fc="#d62828" if (a[0] == 1 and a[1] < 0.05) else COL.get(a[0], "#999999"), ec="none"))
    ax.set_xlim(0, len(acts)); ax.set_ylim(0, 1); ax.set_yticks([]); ax.set_xlabel("step (scene 00861, ep. 4)", labelpad=1, fontsize=6.2); ax.tick_params(axis="x", labelsize=6.0, pad=1, length=2)
    for c, lbl in [("#2a9d8f", "forward"), ("#8ecae6", "turn"), ("#b388c9", "look"), ("#d62828", "blocked")]: ax.plot([], [], "s", color=c, label=lbl, ms=3.6)
    ax.legend(ncol=4, loc="lower center", bbox_to_anchor=(0.5, 1.0), frameon=False, handletextpad=0.1, columnspacing=0.55, fontsize=5.7, borderaxespad=0.15, handlelength=1.0)
    yb = ys - 0.27                                   # bottom of panel (a), tick labels and axis label included
    # (b) height following on raised bathroom floors (floor test, same three episodes)
    bx = 2.07; ax = at(bx, ys, FW - bx - 0.04, ytop - ys); ax.set_title("(b) raised floors", **TT)
    eps = ["00800\nep 10", "00800\nep 15", "00802\nep 3"]; fixed = [27, 29, 41]; follow = [0, 1, 0]; x = np.arange(len(eps)); w = 0.38
    ax.bar(x - w / 2, fixed, w, color="#d62828", label="fixed spawn height"); ax.bar(x + w / 2, follow, w, color="#2a9d8f", label="navmesh floor height")
    for xi, v in zip(x - w / 2, fixed): ax.text(xi, v + 0.8, str(v), ha="center", va="bottom", fontsize=5.8)
    for xi, v in zip(x + w / 2, follow): ax.text(xi, v + 0.8, str(v), ha="center", va="bottom", fontsize=5.8)
    ax.set_xticks(x); ax.set_xticklabels(eps, fontsize=5.9); ax.set_ylabel("blocked forwards per episode", fontsize=6.2, labelpad=1); ax.set_ylim(0, 62); ax.grid(axis="y", alpha=0.3); ax.tick_params(labelsize=5.9, pad=1, length=2)
    ax.legend(fontsize=5.6, loc="upper left", frameon=False, handlelength=0.9, handletextpad=0.3, borderaxespad=0.1); ax.spines[["top", "right"]].set_visible(False)
    # (c) the executor contract: data units are inches
    HC = 0.95; ax = at(0.0, yb - 0.16 - HC, FW, HC); ax.set_xlim(0, FW); ax.set_ylim(0, HC); ax.axis("off")
    ax.text(0.0, HC + 0.04, "(c) executor contract (C2, C3)", fontsize=7.0, fontweight="bold", ha="left", va="bottom")
    def node(x, y, w, h, text, fc="#ffffff", fs=5.6): ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.04", fc=fc, ec="#333333", lw=0.7)); ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs, linespacing=1.15)
    def arr(p, q): ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=6, lw=0.7, color="#333333", shrinkA=0, shrinkB=0))
    r1, r2, r3 = HC - 0.26, HC - 0.26 - 0.1 - 0.34, 0.02   # bottoms of the three rows
    node(0.02, r1, 1.70, 0.25, "height reference: navmesh floor under\nthe body and 0.25 / 0.45 m ahead", fc="#e8f1fa")
    node(1.92, r1, 1.51, 0.25, "drive 0.25 m at 0.5 m/s, holding\nroll, pitch and height"); arr((1.72, r1 + 0.125), (1.92, r1 + 0.125))
    node(1.20, r2, 1.05, 0.34, "contact and < 5 mm\nprogress in 0.15 s?", fc="#fff2cc"); arr((2.07, r1), (2.07, r2 + 0.34))
    node(0.02, r2, 0.98, 0.34, "Blocked: back to the\npre-action x, y, yaw;\ncounted, 0 m moved", fc="#fbe3e3")
    node(2.45, r2, 0.98, 0.34, "Executed: full step;\ngrazing contacts\nallowed, counted", fc="#e3f5e9")
    arr((1.20, r2 + 0.17), (1.00, r2 + 0.17)); arr((2.25, r2 + 0.17), (2.45, r2 + 0.17))
    ax.text(1.10, r2 + 0.2, "yes", fontsize=5.6, fontweight="bold", ha="center", va="bottom"); ax.text(2.35, r2 + 0.2, "no", fontsize=5.6, fontweight="bold", ha="center", va="bottom")
    node(0.02, r3, 3.41, 0.15, "wait for the post-action perception result (≤ 15 s)", fc="#f3f3f3")
    arr((0.51, r2), (0.51, r3 + 0.15)); arr((2.94, r2), (2.94, r3 + 0.15))
    save(fig, "fig3_executor")

# ============================ Fig. 6 — agreement ============================
def fig6():
    sys.path.insert(0, "gazebo_track/analysis"); from paper_tables import habitat_subset, gazebo_run, APEX
    sub = json.load(open("data/gazebo/subset200.json")); ref = habitat_subset(f"{APEX}/c0_subset200/record.txt", sub)
    runs = [gazebo_run(d) for d in sorted(glob.glob("logs/gz/c2p_subset200_r*")) if os.path.isdir(d)]; names = ["r1", "r2", "r3"]
    keys = sorted(k for k in ref if all(k in r for r in runs)); gzm = {k: st.mean(r[k]["spl"] for r in runs) for k in keys}
    CAT = {"bed": "#264653", "chair": "#2a9d8f", "plant": "#8ab17d", "sofa": "#e9c46a", "toilet": "#f4a261", "tv_monitor": "#e76f51"}
    fig, axes = plt.subplots(1, 4, figsize=(W, 2.35), gridspec_kw={"width_ratios": [1, 1, 1, 1.35], "wspace": 0.62})
    for pi, (ax, r, n) in enumerate(zip(axes, runs, names)):
        m = [[sum(1 for k in keys if ref[k]["success"] == h and r[k]["success"] == g) for g in (True, False)] for h in (True, False)]
        ax.imshow(m, cmap="Blues", vmin=0, vmax=len(keys)); ax.set_xticks([0, 1]); ax.set_xticklabels(["Gz success", "Gz fail"]); ax.set_yticks([0, 1]); ax.set_yticklabels(["Hab success", "Hab fail"] if pi == 0 else ["", ""])
        for i in range(2):
            for j in range(2): ax.text(j, i, m[i][j], ha="center", va="center", fontsize=8, color="white" if m[i][j] > len(keys) / 2 else "black")
        ax.set_title(f"C2 {n}: agree {100*(m[0][0]+m[1][1])/len(keys):.1f} %\nHab-only {m[0][1]}, Gz-only {m[1][0]}", fontsize=7)
    ax = axes[-1]
    for c in CAT:
        ks = [k for k in keys if ref[k]["category"] == c]; ax.scatter([ref[k]["spl"] for k in ks], [gzm[k] for k in ks], s=7, color=CAT[c], label={"tv_monitor": "TV"}.get(c, c), alpha=0.85, edgecolor="none")
    ax.plot([0, 1], [0, 1], "--", color="#888888", lw=0.7); ax.set_xlabel("Habitat SPL"); ax.set_ylabel("Gazebo SPL", labelpad=1); ax.legend(fontsize=5.6, ncol=1, handletextpad=0.2, loc="upper left", bbox_to_anchor=(1.02, 1.0), frameon=False, borderaxespad=0); ax.set_aspect("equal"); ax.set_xlim(-0.02, 1.02); ax.set_ylim(-0.02, 1.02)
    ax.set_title(f"per-episode SPL ({len(keys)} episodes)", fontsize=7)
    save(fig, "fig6_agreement")

# ============================ Fig. 8 — renderer ============================
def fig8():
    sys.path.insert(0, "gazebo_track/analysis"); from paper_tables import pearson
    P = []
    for f in sorted(glob.glob("logs/eb/subset20/*/pairs.json")): P += json.load(open(f))
    h = [p["cos_hab"][k] for p in P for k in p["cos_hab"]]; g = [p["cos_gz"][k] for p in P for k in p["cos_hab"]]; gm = [p["cos_gz_matched"][k] for p in P for k in p["cos_hab"]]
    jac = [len(set(p["yolo_hab"]) & set(p["yolo_gz"])) / len(set(p["yolo_hab"]) | set(p["yolo_gz"])) if (set(p["yolo_hab"]) | set(p["yolo_gz"])) else 1.0 for p in P]
    fig = plt.figure(figsize=(W, 2.5)); gs = fig.add_gridspec(1, 3, width_ratios=[1.05, 0.9, 1.7], wspace=0.38)
    ax = fig.add_subplot(gs[0]); ax.scatter(h, g, s=4, color="#bbbbbb", alpha=0.7, edgecolor="none", label="Gazebo raw"); ax.scatter(h, gm, s=4, color="#2a9d8f", alpha=0.7, edgecolor="none", label="brightness-matched")
    lo, hi = min(h + g), max(h + g); ax.plot([lo, hi], [lo, hi], "--", color="#555555", lw=0.7); ax.set_xlabel("BLIP-2 cosine, Habitat"); ax.set_ylabel("BLIP-2 cosine, Gazebo"); ax.legend(fontsize=6, loc="upper left", frameon=False, handletextpad=0.2)
    ax.set_title(f"240 poses × 6 prompts\nr = {pearson(h, g):.2f} raw, {pearson(h, gm):.2f} matched", fontsize=7)
    ax = fig.add_subplot(gs[1]); cats = [("0", lambda j: j == 0), ("0–½", lambda j: 0 < j < 0.5), ("½–1", lambda j: 0.5 <= j < 1), ("1", lambda j: j == 1.0)]
    cnt = [sum(1 for j in jac if f(j)) for _, f in cats]; ax.bar(range(4), cnt, 0.75, color=["#264653"] * 3 + ["#2a9d8f"])
    for i, c in enumerate(cnt): ax.text(i, c + 2, str(c), ha="center", va="bottom", fontsize=6.3)
    ax.set_xticks(range(4)); ax.set_xticklabels([c for c, _ in cats]); ax.set_xlabel("YOLOv7 label-set Jaccard"); ax.set_ylabel("poses"); ax.set_ylim(0, max(cnt) * 1.15); ax.spines[["top", "right"]].set_visible(False)
    ax.set_title(f"identical labels: {100*st.mean(j == 1.0 for j in jac):.0f} % of poses\nmean Jaccard {st.mean(jac):.2f}", fontsize=7)
    EX = ["00810-CrMo8WxCyVb", "00831-yr17PDCnDDW"]; ss = [json.load(open(f"logs/eb/subset20/{s}/pairs.json"))[0] for s in EX]   # SSIM of the pictured pose pair, not the scene mean
    ax = fig.add_subplot(gs[2]); ims = [mpimg.imread(f"logs/eb/subset20/{s}/pair_00.png")[:, :, :3] for s in EX]
    ims = [np.hstack([i[:, :i.shape[1] // 2], np.ones((i.shape[0], 8, 3)), i[:, i.shape[1] // 2:]]) for i in ims]   # white gutter between the Habitat and Gazebo halves
    Wm = max(i.shape[1] for i in ims); canvas = np.ones((sum(i.shape[0] for i in ims) + 8, Wm, 3)); y = 0
    for i in ims: canvas[y:y + i.shape[0], :i.shape[1]] = i[..., :3]; y += i.shape[0] + 8
    ax.imshow(canvas); ax.axis("off"); ax.set_title("same pose: Habitat (left), Gazebo raw (right)", fontsize=7)
    y = 0
    for s, q, i in zip(EX, ss, ims):
        ax.text(6, y + 6, f"scene {s[:5]}: SSIM {q['ssim']:.2f} raw, {q['ssim_matched']:.2f} matched", fontsize=5.8, color="white", va="top", ha="left", bbox=dict(fc="black", alpha=0.55, lw=0, pad=1.2)); y += i.shape[0] + 8
    save(fig, "fig8_renderer")

# ============================ Fig. 14 — shared agent architecture (one column) ============================
AGENT_COL = {"ApexNav": "#264653", "VLFM": "#2a9d8f", "ASCENT": "#f4a261"}
def fig14():
    """the modular pipeline that ApexNav, VLFM and ASCENT share (agent-specific parts as coloured tags) and the two interfaces
    where the simulators differ: how often frames reach the agent (1) and how the discrete action is executed (2)"""
    fig = plt.figure(figsize=(3.45, 2.55)); ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 345); ax.set_ylim(0, 255); ax.axis("off")   # 1 unit = 0.01 in
    R = fig.canvas.get_renderer(); HI = "#e76f51"; LH = 10.2   # interface colour, line pitch at 6.3 pt
    def box(x, y, w, h, fc="#ffffff", ec="#264653"): ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=3.5", fc=fc, ec=ec, lw=0.7))
    def text(x, y, s, fs=6.3, **k): return ax.text(x, y, s, fontsize=fs, va="top", linespacing=1.12, **k)
    def title(x, y, s): return text(x, y, s, fs=6.5, fontweight="bold", color="#1d3540")
    def tag(x, y, *names):   # agent tags in a row; returns the x where the note text starts
        for n in names:
            t = ax.text(x + 1.5, y - 0.6, n, fontsize=6.0, va="top", fontweight="bold", color="black" if n == "ASCENT" else "white",
                        bbox=dict(boxstyle="round,pad=0.16,rounding_size=0.45", fc=AGENT_COL[n], ec="none"))
            x += t.get_window_extent(R).width / fig.dpi * 100 + 6.5
        return x
    def arrow(p, q, color="#333333", lw=0.8): ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=6, lw=lw, color=color, shrinkA=0, shrinkB=0))
    def badge(x, y, n): ax.add_patch(Circle((x, y), 5.0, fc=HI, ec="none", zorder=5)); ax.text(x, y - 0.2, str(n), fontsize=6.0, color="white", fontweight="bold", ha="center", va="center", zorder=6)
    # the simulator: the two interfaces, Habitat against Gazebo
    box(2, 214, 341, 39, fc="#f2f2f2", ec="#777777")
    title(6, 250, "simulator"); text(6, 239, "Habitat", fontweight="bold"); text(6, 228.5, "Gazebo", fontweight="bold")
    badge(66, 245.5, 1); title(74, 250, "observations"); text(60, 239, "one frame per action"); text(60, 228.5, "4 Hz, or one per action")
    badge(208, 245.5, 2); title(216, 250, "action execution"); text(202, 239, "kinematic navmesh step"); text(202, 228.5, "physical body, contacts")
    # (1): RGB-D frame and pose into both branches
    ax.plot([172, 172], [214, 199], color=HI, lw=1.0); ax.plot([85, 253], [199, 199], color=HI, lw=1.0)
    arrow((85, 199), (85, 189), HI, 1.0); arrow((253, 199), (253, 189), HI, 1.0); badge(172, 206.5, 1); text(180, 211.5, "RGB-D frame + pose", fs=6.0, color="#7a2e1d")
    # exploration branch
    box(2, 144, 166, 45); text(6, 186.5, "obstacle map, frontiers;\nvalue map: BLIP-2 image–text\nscore of each view")
    x = tag(6, 155.5, "ASCENT"); text(x, 155.5, "one map per floor")
    arrow((85, 144), (85, 137)); box(2, 68, 166, 69); title(6, 134.5, "frontier selection")
    x = tag(6, 123.5, "ApexNav"); text(x, 123.5, "tour of high-value\nfrontiers, else nearest")
    x = tag(6, 102.0, "VLFM"); text(x, 102.0, "highest value")
    x = tag(6, 91.0, "ASCENT"); text(x, 91.0, "language model picks\namong the top 3")
    # detection branch
    box(176, 155, 154, 34); text(180, 186.5, "GroundingDINO, YOLOv7,\nMobileSAM masks")
    x = tag(180, 166.0, "ASCENT"); text(x, 166.0, "D-FINE, not YOLOv7")
    arrow((253, 155), (253, 145)); box(176, 129, 154, 16); text(253, 141.5, "object map", ha="center")
    arrow((253, 129), (253, 121)); box(176, 68, 154, 53); title(180, 118.5, "target decision")
    x = tag(180, 107.5, "ApexNav"); text(x, 107.5, "fused over views;\nconfusable classes\nas counter-evidence")
    # goal, local planner, action; (2): the action goes back to the simulator
    arrow((85, 68), (85, 60)); arrow((253, 68), (253, 60)); box(2, 46, 328, 14, fc="#f6f6f6")
    text(166, 57.0, "goal: the selected frontier, or the target object", ha="center")
    arrow((85, 46), (85, 39)); box(2, 2, 163, 37); title(6, 36.0, "local planner")
    x = tag(6, 25.0, "ApexNav"); text(x, 25.0, "path search on its map")
    x = tag(6, 14.0, "VLFM", "ASCENT"); text(x, 14.0, "PointNav policy")
    arrow((165, 20.5), (175, 20.5)); box(175, 2, 155, 37); title(179, 36.0, "discrete action")
    text(179, 25.0, "forward 0.25 m, turn 30°,\nlook ±30°, stop")
    ax.plot([330, 337, 337], [20.5, 20.5, 205], color=HI, lw=1.0); arrow((337, 205), (337, 214), HI, 1.0); badge(337, 120, 2)
    save(fig, "fig14_architecture")

# ============================ Fig. 15 — outcome classes, C0 / C2 / C2-ps (one column) ============================
CLS_COL = {"success": "#2a9d8f", "false_positive": "#e76f51", "no_frontier": "#8ab17d", "stuck": "#f4a261", "step_budget": "#264653", "other": "#999999"}   # as fig9 (make_result_figures.py)
def fig15():
    """outcome classes of ApexNav on the frozen subset: Habitat C0 and every repeat of Gazebo C2 and C2-ps, from the loaders of
    Table 5 (paper_tables.py); prints the counts it draws"""
    sys.path.insert(0, "gazebo_track/analysis"); from paper_tables import habitat_subset, gazebo_run, APEX
    sub = json.load(open("data/gazebo/subset200.json")); ref = habitat_subset(f"{APEX}/c0_subset200/record.txt", sub)
    reps = lambda pat: [gazebo_run(d) for d in sorted(glob.glob(pat)) if os.path.isdir(d)]
    rows = [("Habitat C0", "", ref)] + [("Gazebo C2", f"repeat {i}", r) for i, r in enumerate(reps("logs/gz/c2p_subset200_r*"), 1)] \
         + [("Gazebo C2-ps", f"repeat {i}", r) for i, r in enumerate(reps("logs/gz/c2s_subset200_r*"), 1)]
    ORDER = [("success", "success"), ("false_positive", "false-positive stop"), ("stuck", "planner stuck"), ("step_budget", "step budget"),
             ("no_frontier", "no frontier left"), ("other", "other")]
    Y = [0, 1.3, 2.3, 3.3, 4.6, 5.6, 6.6]
    fig = plt.figure(figsize=(3.45, 1.72)); ax = fig.add_axes([0.9 / 3.45, 0.27 / 1.72, 2.16 / 3.45, 1.08 / 1.72])
    for y, (grp, lab, r) in zip(Y, rows):
        n = len(r); cnt = {c: sum(1 for e in r.values() if e["cls"] == c) for c, _ in ORDER}; assert n == 200 and sum(cnt.values()) == n, (grp, lab, n)
        left = 0
        for c, _ in ORDER:
            v = 100 * cnt[c] / n; ax.barh(y, v, 0.8, left=left, color=CLS_COL[c], edgecolor="white", lw=0.4)
            if c in ("success", "false_positive"): ax.text(left + v / 2, y, str(cnt[c]), ha="center", va="center", fontsize=6.0, color="white" if c == "success" else "black")
            left += v
        w = None if grp.startswith("Habitat") else sum(1 for e in r.values() if e["wedge"])
        ax.text(102.5, y, "–" if w is None else str(w), ha="left", va="center", fontsize=6.2, color="#7f0000", clip_on=False)
        print(f"fig15 {grp} {lab or '':9s} n={n} " + " ".join(f"{c}={cnt[c]}" for c, _ in ORDER) + f" wedged={w}")
    ax.text(102.5, -1.05, "wedged", ha="left", va="center", fontsize=6.0, color="#7f0000", clip_on=False)
    ax.set_ylim(7.15, -0.55); ax.set_xlim(0, 100); ax.set_yticks(Y); ax.set_yticklabels([lab for _, lab, _ in rows], fontsize=6.5)
    ax.tick_params(axis="y", length=0, pad=2); ax.tick_params(axis="x", labelsize=6.5, pad=1.5, length=2)
    ax.set_xlabel("share of the 200 episodes (%)", fontsize=6.8, labelpad=1.5); ax.spines[["top", "right", "left"]].set_visible(False)
    tr = mtr.blended_transform_factory(fig.transFigure, ax.transData)
    for grp, ys in (("Habitat\nC0", Y[:1]), ("Gazebo\nC2", Y[1:4]), ("Gazebo\nC2-ps", Y[4:])):
        ax.text(0.012, st.mean(ys), grp, transform=tr, ha="left", va="center", fontsize=6.5, fontweight="bold", color="#1d3540", linespacing=1.1)
    fig.legend([Rectangle((0, 0), 1, 1, fc=CLS_COL[c], ec="none") for c, _ in ORDER], [lab for _, lab in ORDER], loc="upper center", bbox_to_anchor=(0.5, 1.015), ncol=3, fontsize=6.0, frameon=False, handlelength=1.0,
               handleheight=0.8, handletextpad=0.35, columnspacing=0.9, borderaxespad=0, labelspacing=0.25)
    save(fig, "fig15_outcomes")

# ============================ Fig. 16 — one episode under three conditions (one column) ============================
def fig16():
    """scene 00829, episode 22 (toilet): top-down navmesh (make_videos.topdown) with the paths of the two H-ROS repeats and the
    three repeats of C2 and C2-ps, dead-reckoned from the achieved motion of every action in the episode records (the closure
    error against the logged final pose is printed), and the camera view at the stop of C2 and C2-ps (repeat 1)"""
    sys.path.insert(0, "docs/paper"); from make_videos import topdown
    SC, KEY, IDX, EPF = "00829-QaLdnwvtxbs", "QaLdnwvtxbs", 22, "ep_022_id2_toilet"
    ep = [e for e in json.load(open(f"data/gazebo/episodes/{KEY}.json"))["episodes"] if e["index"] == IDX][0]
    td, to_px = topdown(SC, ep["start_position_hab"][1])
    def path(rec):   # start pose + achieved forward distance / turn angle of each action
        x, y = ep["start_position_ros"][:2]; th = ep["start_yaw_ros"]; P = [(x, y)]
        for a, ach, *_ in rec["actions"]:
            if a == 1: x += ach * math.cos(th); y += ach * math.sin(th)
            elif a in (2, 3): th += ach
            P.append((x, y))
        return P
    CONDS = [("Habitat (H-ROS)", "logs/gz/hab_apexnav_srv_r*", "#264653", (0, (3.0, 1.3))), ("Gazebo C2", "logs/gz/c2p_subset200_r*", "#e76f51", "-"),
             ("Gazebo C2-ps", "logs/gz/c2s_subset200_r*", "#2a9d8f", "-")]
    X0, X1, Y0, Y1 = 3, 152, 3, 172   # crop of the floor in navmesh pixels (0.05 m), holds every path and the goal
    FW = 1.36; FHt = FW * 0.75; PW = 3.45 - FW - 0.08; PH = PW * (Y1 - Y0) / (X1 - X0); LG = 0.27; FH = 0.13 + 2 * FHt + 0.19 + LG
    fig = plt.figure(figsize=(3.45, FH)); ax = fig.add_axes([0, (FH - PH) / FH, PW / 3.45, PH / FH])
    ax.imshow(td, cmap="Greys", alpha=0.35, origin="upper", interpolation="nearest"); ax.set_xlim(X0, X1); ax.set_ylim(Y1, Y0); ax.axis("off")
    vp = np.array([to_px(v[0], v[1]) for g in ep["goals"] for v in g["view_points_ros"]]); ax.plot(vp[:, 0], vp[:, 1], ".", color="#e9c46a", ms=2.0, mew=0, zorder=2)
    gx, gy = to_px(*ep["goals"][0]["position_ros"][:2]); ax.plot(gx, gy, "*", ms=7, color="#e9c46a", mec="#264653", mew=0.5, zorder=6)
    ax.text(gx + 4, gy, "toilet", fontsize=6.5, va="center", zorder=6)
    stops = {}
    for lab, pat, col, ls in CONDS:
        for d in sorted(glob.glob(pat)):
            if not os.path.isdir(d): continue
            rec = json.load(open(f"{d}/{SC}/{EPF}.json")); P = path(rec); f = rec["final_pose_ros"]; px = np.array([to_px(*p) for p in P])
            ax.plot(px[:, 0], px[:, 1], color=col, ls=ls, lw=0.8, alpha=0.9, zorder=3, solid_capstyle="round")
            ax.plot(*px[-1], "s", ms=3.2, color=col, mec="white", mew=0.4, zorder=5); stops.setdefault(lab, []).append(px[-1])
            nb = sum(1 for a in rec["actions"] if a[0] == 1 and a[1] < 0.05)
            print(f"fig16 {d}: success={rec['success']} stop={rec['stopped']} expl_state={rec.get('expl_state')} steps={rec['steps']} dtg={rec['distance_to_goal']:.2f} "
                  f"spl={rec['spl']:.2f} L={rec['path_length']:.2f} contacts={rec['collisions']} blocked={nb} closure={math.hypot(P[-1][0] - f[0], P[-1][1] - f[1]):.3f} m")
    sx, sy = to_px(*ep["start_position_ros"][:2])
    ax.plot(sx, sy, "o", ms=4.2, color="black", mec="white", mew=0.5, zorder=6); ax.text(sx + 4, sy + 1, "start", fontsize=6.5, va="center", zorder=6)
    cx, cy = np.mean(stops["Gazebo C2"], axis=0); ax.text(cx + 4, cy, "C2 stop", fontsize=6.5, va="center", color="#b3412a", zorder=6)
    ax.plot([X0 + 40, X0 + 80], [Y1 - 3, Y1 - 3], color="black", lw=1.2, solid_capstyle="butt"); ax.text(X0 + 60, Y1 - 5, "2 m", fontsize=6.3, ha="center", va="bottom")
    H = [plt.Line2D([], [], color=c, ls=ls, lw=1.0) for _, _, c, ls in CONDS]; S = plt.Line2D([], [], ls="none", marker="s", ms=3.2, color="#777777", mec="white", mew=0.4)
    V = plt.Line2D([], [], ls="none", marker="o", ms=2.4, color="#e9c46a", mew=0)
    fig.legend([H[0], S, H[1], V, H[2]], [CONDS[0][0], "stop", CONDS[1][0], "goal view points", CONDS[2][0]], loc="lower center", bbox_to_anchor=(0.5, 0.0), ncol=3,
               fontsize=6.3, frameon=False, handlelength=1.6, handletextpad=0.4, columnspacing=1.2, borderaxespad=0.05, labelspacing=0.25)
    for k, (d, step, lab, col) in enumerate([("logs/gz/c2p_subset200_r1", 79, "C2 stop: a sofa", "#e76f51"), ("logs/gz/c2s_subset200_r1", 100, "C2-ps stop: the toilet", "#2a9d8f")]):
        top = FH - 0.13 - k * (FHt + 0.19)
        a = fig.add_axes([(PW + 0.08) / 3.45, (top - FHt) / FH, FW / 3.45, FHt / FH]); a.imshow(mpimg.imread(f"{d}/{SC}/frames_{EPF[3:]}/step_{step:03d}.png")); a.set_xticks([]); a.set_yticks([])
        for s in a.spines.values(): s.set_color(col); s.set_linewidth(1.0)
        fig.text((PW + 0.08) / 3.45, (top + 0.03) / FH, lab, fontsize=6.5, va="bottom")
    save(fig, "fig16_episode")

# ============================ Fig. 17 — transfer across agents and bodies (one column) ============================
def fig17():
    """forest plot of the paired ΔSR with its 95 % bootstrap CI, from docs/paper/tables/numbers_agents.json (written by
    make_agents.py together with Table 13c); prints every value it draws"""
    sys.path.insert(0, "gazebo_track/analysis"); from paper_tables import hu
    J = json.load(open("docs/paper/tables/numbers_agents.json")); num = lambda s: float(s.replace("−", "-"))
    rows = []   # (label, reference SR, test SR, dSR, lo, hi)
    for a in ("ApexNav", "VLFM", "ASCENT"):
        d = J[a]; rows.append((a, d["hab_SR"], st.mean(d["gz_SR"]), d["dSR"], *d["dSR_ci"]))
    LAB = {"all episodes": "all episodes", "drivable shortest path": "drivable path", "blocked shortest path": "step on the path"}
    for lab, n, ref, test, dci, *_ in J["turtlebot"]["rows"]:
        m = re.match(r"\s*([-−+]?[\d.]+)\s*\[([-−+]?[\d.]+),\s*([-−+]?[\d.]+)\]", dci)
        rows.append((f"{LAB[lab]} ({n})", num(ref.split("±")[0]), num(test.split("±")[0]), *(num(g) for g in m.groups())))
    Y = [0.9, 1.9, 2.9, 5.0, 6.0, 7.0]; HEAD = [(0, "agents: Gazebo C2-ps minus Habitat ROS server"), (4.1, "body: TurtleBot 4 minus cylinder (ApexNav)")]
    fig = plt.figure(figsize=(3.45, 1.95)); ax = fig.add_axes([1.1 / 3.45, 0.3 / 1.95, 1.36 / 3.45, 1.6 / 1.95])
    COL = [AGENT_COL["ApexNav"], AGENT_COL["VLFM"], AGENT_COL["ASCENT"]] + ["#e76f51"] * 3
    tr = mtr.blended_transform_factory(fig.transFigure, ax.transData)
    for y, (lab, ref, test, d, lo, hi), c in zip(Y, rows, COL):
        ax.plot([lo, hi], [y, y], color=c, lw=1.3, solid_capstyle="butt"); ax.plot([lo, lo], [y - 0.16, y + 0.16], color=c, lw=0.9); ax.plot([hi, hi], [y - 0.16, y + 0.16], color=c, lw=0.9)
        ax.plot(d, y, "o", ms=3.6, color=c, mec="white", mew=0.4, zorder=3)
        ax.text(0.03, y, lab, transform=tr, ha="left", va="center", fontsize=6.5)
        ax.text(2.56 / 3.45, y, f"{hu(ref)} → {hu(test)}", transform=tr, ha="left", va="center", fontsize=6.3)
        ax.text(3.43 / 3.45, y, hu(d, sign=True).replace("-", "−"), transform=tr, ha="right", va="center", fontsize=6.3, fontweight="bold")
        print(f"fig17 {lab:24s} ref SR {ref:.2f}  test SR {test:.2f}  dSR {d:+.2f} [{lo:.2f}, {hi:.2f}]")
    for y, h in HEAD: ax.text(0.03, y, h, transform=tr, ha="left", va="center", fontsize=6.5, fontweight="bold", color="#1d3540", zorder=4, bbox=dict(fc="white", ec="none", pad=0.4))   # header boxed so the zero line passes behind it
    ax.text(2.56 / 3.45, -0.95, "SR (%)", transform=tr, ha="left", va="center", fontsize=6.3, color="#555555")
    ax.text(3.43 / 3.45, -0.95, "ΔSR", transform=tr, ha="right", va="center", fontsize=6.3, color="#555555")
    ax.axvline(0, ls="--", lw=0.7, color="#555555", zorder=0); ax.set_ylim(7.55, -0.5); ax.set_yticks([]); ax.set_xlim(-62, 14)
    ax.set_xticks([-60, -40, -20, 0]); ax.set_xticklabels(["−60", "−40", "−20", "0"]); ax.tick_params(axis="x", labelsize=6.5, pad=1.5, length=2)
    ax.grid(axis="x", alpha=0.25, lw=0.5); ax.spines[["top", "right", "left"]].set_visible(False)
    ax.set_xlabel("ΔSR, test minus reference (percentage points)", fontsize=6.8, labelpad=1.5)
    save(fig, "fig17_agents")

# ============================ Fig. 18 — where the false-positive stops are (supplement, one column) ============================
def fig18():
    """ECDF of the geodesic distance to the goal at ApexNav's false-positive stops on the frozen subset (Habitat C0, every repeat of
    C2 and C2-ps; loaders of Table 5). A stop with no navigable path to the goal (distance logged as 99 m) is drawn in its own
    column at the right; medians count those stops as farther than any finite distance. Prints n, no-path count and medians"""
    sys.path.insert(0, "gazebo_track/analysis"); from paper_tables import habitat_subset, gazebo_run, APEX, hu
    sub = json.load(open("data/gazebo/subset200.json")); NP = 30.0   # x position of the no-path column
    fp = lambda r: [e["dtg"] for e in r.values() if e["cls"] == "false_positive"]
    reps = lambda pat: [fp(gazebo_run(d)) for d in sorted(glob.glob(pat)) if os.path.isdir(d)]
    GR = [("Habitat C0", [fp(habitat_subset(f"{APEX}/c0_subset200/record.txt", sub))], "#264653", 1.3),
          ("Gazebo C2", reps("logs/gz/c2p_subset200_r*"), "#e76f51", 0.8), ("Gazebo C2-ps", reps("logs/gz/c2s_subset200_r*"), "#2a9d8f", 0.8)]
    fig = plt.figure(figsize=(3.45, 1.75)); ax = fig.add_axes([0.42 / 3.45, 0.34 / 1.75, 2.98 / 3.45, 1.37 / 1.75])
    H, L = [], []
    for lab, runs, col, lw in GR:
        for k, v in enumerate(runs):
            x = np.sort([NP if d >= 99.0 else d for d in v]); y = 100 * np.arange(1, len(x) + 1) / len(x)
            h, = ax.step(np.r_[0.1, x], np.r_[0, y], where="post", color=col, lw=lw, alpha=0.95 if lw > 1 else 0.85, zorder=3 if lw > 1 else 2)
            print(f"fig18 {lab} repeat {k + 1}: n={len(v)} no-path={sum(d >= 99.0 for d in v)} median={st.median(v):.2f} m "
                  f"finite min/max={min(d for d in v if d < 99):.2f}/{max(d for d in v if d < 99):.2f} m within 1 cm of 0.2 m={sum(0.2 < d <= 0.21 for d in v)}")
        allv = [d for v in runs for d in v]; med = st.median(allv)
        print(f"fig18 {lab} pooled: n={len(allv)} median={med:.2f} m")
        H.append(h); L.append(f"{lab}: {hu(med)} m")
    ax.axhline(50, ls=":", lw=0.6, color="#777777", zorder=1); ax.axvline(0.2, ls="--", lw=0.6, color="#555555", zorder=1)
    ax.text(0.215, 97, "success\nradius", fontsize=6.0, va="top", ha="left", color="#555555", linespacing=1.05)
    ax.set_xscale("log"); ax.set_xlim(0.15, 42); ax.set_ylim(0, 102)
    ax.set_xticks([0.2, 0.5, 1, 2, 5, 10, NP]); ax.set_xticklabels(["0.2", "0.5", "1", "2", "5", "10", "no path"]); ax.minorticks_off()
    for x in (19.0, 20.6): ax.plot([x / 1.025, x * 1.025], [-2.0, 2.0], color="black", lw=0.6, clip_on=False, zorder=5)   # axis break before the no-path column
    ax.set_yticks([0, 25, 50, 75, 100]); ax.tick_params(labelsize=6.5, pad=1.5, length=2)
    ax.set_xlabel("geodesic distance to the goal at the false-positive stop (m)", fontsize=6.8, labelpad=1.5)
    ax.set_ylabel("stops (cumulative %)", fontsize=6.8, labelpad=1.5); ax.spines[["top", "right"]].set_visible(False)
    ax.legend(H, L, loc="lower right", bbox_to_anchor=(1.0, 0.025), fontsize=6.2, title="median distance", title_fontsize=6.2, frameon=False, handlelength=1.1,
              labelspacing=0.25, borderaxespad=0.1, handletextpad=0.5, alignment="left")
    save(fig, "fig18_fp_distance")

# ============================ Fig. 19 — what the camera saw at false-positive stops (supplement, one column) ============================
def fig19():
    """camera view at the false-positive stops of the first C2 repeat, chosen by rule: every episode in which that repeat stopped
    falsely 1 m or more from the goal (finite distance) while Habitat C0 and all three C2-ps repeats succeeded; ordered by the
    distance. Prints the selection with the contacts and blocked moves of each episode"""
    sys.path.insert(0, "gazebo_track/analysis"); from paper_tables import habitat_subset, gazebo_run, APEX, hu, CAT_NAME
    sub = json.load(open("data/gazebo/subset200.json")); c0 = habitat_subset(f"{APEX}/c0_subset200/record.txt", sub)
    ps = [gazebo_run(d) for d in sorted(glob.glob("logs/gz/c2s_subset200_r*")) if os.path.isdir(d)]; RUN = "logs/gz/c2p_subset200_r1"
    sel = sorted((e["dtg"], k, e) for k, e in gazebo_run(RUN).items() if e["cls"] == "false_positive" and 1.0 <= e["dtg"] < 99.0
                 and c0[k]["success"] and all(r[k]["success"] for r in ps))
    assert len(ps) == 3 and len(sel) == 6, (len(ps), len(sel))
    G = 0.06; FW = (3.45 - 2 * G) / 3; FHt = FW * 0.75; LH = 0.13; FH = 2 * (LH + FHt) + G   # frames keep 4:3, gaps of 0.06 in
    fig = plt.figure(figsize=(3.45, FH))
    for n, (d, (sc, idx), e) in enumerate(sel):
        fd = glob.glob(f"{RUN}/{sc}/frames_{idx:03d}_*")[0]; last = max(int(f[-7:-4]) for f in glob.glob(f"{fd}/step_*.png"))
        r, c = divmod(n, 3); x0 = c * (FW + G); top = FH - r * (LH + FHt + G)
        a = fig.add_axes([x0 / 3.45, (top - LH - FHt) / FH, FW / 3.45, FHt / FH]); a.imshow(mpimg.imread(f"{fd}/step_{e['steps']:03d}.png"))
        a.set_xticks([]); a.set_yticks([])
        for s in a.spines.values(): s.set_color("#e76f51"); s.set_linewidth(0.8)
        fig.text(x0 / 3.45, (top - LH + 0.025) / FH, CAT_NAME.get(e["category"], e["category"]), fontsize=6.5, fontweight="bold", va="bottom")
        fig.text((x0 + FW) / 3.45, (top - LH + 0.025) / FH, f"{hu(d)} m" + (", wedged" if e["wedge"] else ""), fontsize=6.3, ha="right", va="bottom")
        print(f"fig19 {sc} episode {idx} {e['category']}: dtg={d:.2f} m steps={e['steps']} last frame={last} contacts={e['collisions']} blocked={e['blocked']} wedged={e['wedge']}")
    save(fig, "fig19_stop_gallery")

# ============================ Fig. 20 — the wheeled body and steps on the path (supplement, one column) ============================
def fig20():
    """ApexNav with the cylinder (C2-ps) and the TurtleBot 4 (C4-ps, final guard rules: the c4f repeats of Table 14), split by
    whether the shortest path is drivable for the wheeled robot (logs/gz/path_steps.csv, as make_agents.py): (a) success rate,
    mean over the three repeats with each repeat as a dot; (b) the TurtleBot's climb blocks and cliff blocks per episode.
    Prints every value it draws"""
    import csv; sys.path.insert(0, "gazebo_track/analysis"); from paper_tables import gazebo_run, hu
    steps = {(r["scene"], int(r["index"])): r["blocked"] == "False" for r in csv.DictReader(open("logs/gz/path_steps.csv"))}
    reps = lambda pat: [gazebo_run(d) for d in sorted(glob.glob(pat)) if os.path.isdir(d)]
    cyl, tb = reps("logs/gz/c2s_subset200_r*"), reps("logs/gz/c4f_subset200_r*"); assert len(cyl) == len(tb) == 3
    keys = sorted(tb[0]); assert len(keys) == 200 and all(sorted(r) == keys for r in cyl + tb)
    G = [("drivable\npath", [k for k in keys if steps[k]]), ("step on\nthe path", [k for k in keys if not steps[k]])]
    print("fig20 episodes: " + ", ".join(f"{lab.replace(chr(10), ' ')} {len(ks)}" for lab, ks in G))
    fig = plt.figure(figsize=(3.45, 1.85)); A = fig.add_axes([0.36 / 3.45, 0.3 / 1.85, 1.2 / 3.45, 1.22 / 1.85]); B = fig.add_axes([2.16 / 3.45, 0.3 / 1.85, 1.2 / 3.45, 1.22 / 1.85])
    rng = np.random.default_rng(0)
    def bars(ax, series, wd=0.36):   # series: [(label, colour, [[per-repeat values] per group])]
        for j, (lab, col, vals) in enumerate(series):
            for g, v in enumerate(vals):
                x = g + (j - (len(series) - 1) / 2) * wd; m = st.mean(v)
                ax.bar(x, m, wd * 0.92, color=col, alpha=0.85, edgecolor="none", label=lab if g == 0 else None)
                ax.plot(x + rng.uniform(-0.07, 0.07, len(v)), v, "o", ms=2.2, color="black", mec="white", mew=0.3, zorder=3)
                yield x, m, v
        ax.set_xticks(range(len(G))); ax.set_xticklabels([f"{lab} ({len(ks)})" for lab, ks in G], fontsize=6.5, linespacing=1.05)
        ax.tick_params(axis="x", length=0, pad=2); ax.tick_params(axis="y", labelsize=6.5, pad=1.5, length=2); ax.spines[["top", "right"]].set_visible(False)
    sr = lambda runs: [[100 * st.mean(r[k]["success"] for k in ks) for r in runs] for _, ks in G]
    for x, m, v in bars(A, [("cylinder (C2-ps)", "#2a9d8f", sr(cyl)), ("TurtleBot 4 (C4-ps)", "#e76f51", sr(tb))]):
        A.text(x, max(v) + 2.5, hu(m), ha="center", va="bottom", fontsize=6.2); print(f"fig20 (a) x={x:+.2f} SR mean {m:.2f} repeats " + "/".join(f"{y:.2f}" for y in v))
    A.set_ylim(0, 100); A.set_yticks([0, 25, 50, 75, 100]); A.set_ylabel("success rate (%)", fontsize=6.8, labelpad=1.5)
    per = lambda f: [[sum(r[k][f] for k in ks) / len(ks) for r in tb] for _, ks in G]
    for x, m, v in bars(B, [("climb blocks", "#e9c46a", per("climb_blocks")), ("cliff blocks", "#264653", per("cliff_blocks"))]):
        print(f"fig20 (b) x={x:+.2f} per episode mean {m:.3f} repeats " + "/".join(f"{y:.3f}" for y in v))
    for f in ("climb_blocks", "cliff_blocks"):
        for (lab, ks) in G: print(f"fig20 (b) {f} {lab.replace(chr(10), ' ')}: totals per repeat " + "/".join(str(sum(r[k][f] for k in ks)) for r in tb))
    B.set_ylim(0, 17); B.set_ylabel("TurtleBot blocks per episode", fontsize=6.8, labelpad=1.5)
    for ax, t in ((A, "(a)"), (B, "(b)")):
        ax.legend(loc="lower left", bbox_to_anchor=(-0.02, 1.0), fontsize=6.2, frameon=False, handlelength=1.0, handleheight=0.8, labelspacing=0.2, borderaxespad=0.1, ncol=1)
        ax.text(-0.3 if ax is A else -0.28, 1.2, t, transform=ax.transAxes, fontsize=7, fontweight="bold", va="top")
    save(fig, "fig20_turtlebot_steps")

if __name__ == "__main__":
    ALL = [fig1, fig3, fig6, fig8, fig14, fig15, fig16, fig17, fig18, fig19, fig20]; pick = sys.argv[1:]   # optional: names of the figures to redraw, e.g. fig1 fig3
    for f in [f for f in ALL if not pick or f.__name__ in pick]:
        try: f()
        except Exception as e: print(f.__name__, "FAILED:", e)
