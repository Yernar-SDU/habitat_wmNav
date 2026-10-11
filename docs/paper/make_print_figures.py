#!/usr/bin/env python
"""Print-size versions of the two-column figures (7.1 in wide, 7–8 pt type) so they are placed at scale ≈ 1 in the IEEEtran
manuscript. Writes <stem>_print.pdf/png next to the drafting versions; build_tex.py prefers *_print.pdf when present.
   FIGDIR=docs/paper/latex/figures ~/miniconda3/envs/apexnav/bin/python docs/paper/make_print_figures.py"""
import glob, json, math, os, re, statistics as st, sys, numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt, matplotlib.image as mpimg, matplotlib.transforms as mtr
from matplotlib.patches import Rectangle, FancyBboxPatch, FancyArrowPatch
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); os.chdir(ROOT)
OUT = os.environ.get("FIGDIR", "docs/paper/latex/figures"); os.makedirs(OUT, exist_ok=True)
plt.rcParams.update({"font.size": 7.5, "axes.titlesize": 8, "axes.labelsize": 7.5, "xtick.labelsize": 6.8, "ytick.labelsize": 6.8, "legend.fontsize": 6.8, "font.family": "DejaVu Sans"})
W = 7.1   # text width in inches (IEEEtran journal 7.16)
def save(fig, stem): fig.savefig(f"{OUT}/{stem}_print.pdf", bbox_inches="tight", pad_inches=0.02); fig.savefig(f"{OUT}/{stem}_print.png", dpi=200, bbox_inches="tight", pad_inches=0.02); plt.close(fig); print(stem + "_print")

# ============================ Fig. 1 — overview ============================
def fig1():
    """overview: one agent process, two worlds; the Gazebo box shows both bodies (chase-camera crops from docs/presentation/img,
    the frames of docs/paper/videos/physics_final.mp4 and physics_tb4_chair.mp4)"""
    from PIL import Image, ImageEnhance
    fig, ax = plt.subplots(figsize=(W, 3.2)); ax.axis("off")
    C = dict(hab="#cfe3f3", gz="#d9ead3", shared="#fff2cc", grey="#f0f0f0")
    def box(x, y, w, h, title, lines=(), fc="#ffffff", ls=6.0, lh=3.3, tf=6.5, top=4.7):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.3,rounding_size=0.8", fc=fc, ec="#333333", lw=0.8))
        ax.text(x + w / 2, y + h - 1.2, title, ha="center", va="top", fontsize=tf, fontweight="bold")
        for k, l in enumerate(lines): ax.text(x + 0.9, y + h - top - lh * k, l, ha="left", va="top", fontsize=ls)
    def arrow(p, q, ls="-", color="#333333"): ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=7, lw=0.8, ls=ls, color=color, shrinkA=1, shrinkB=1))
    lab = dict(ha="center", fontsize=5.8, linespacing=1.25, color="#1f4e79")
    # column 1: the world and the body
    box(0.5, 25, 25.5, 19, "Habitat-Sim (C0, C1, H-ROS)", tf=6.1, lines= ["kinematic cylinder on navmesh", "0.25 m teleports, 30° turns", "sliding off (C0) / on (C1)", "noiseless GPS + compass"], fc=C["hab"])
    box(0.5, 2, 25.5, 19, "Gazebo Harmonic (C2–C4)", ["HM3D scan → static world"], C["gz"], ls=5.8)
    for x0, f, cap in ((1.5, "thumb_cylinder", "hovering cylinder\n(C2, C2-ps, C3)"), (14.4, "thumb_turtlebot", "TurtleBot 4\n(C4-ps)")):
        im = ImageEnhance.Brightness(Image.open(f"docs/paper/figures/{f}.png").convert("RGB")).enhance(1.3); iw, ih = im.size
        h = 9.0; w = h * (iw / ih) * (3.2 / 48.5) / (W / 101.0)   # keep the image's aspect ratio in data units
        ax.imshow(np.asarray(im), extent=(x0, x0 + w, 5.6, 5.6 + h), aspect="auto", zorder=3, interpolation="lanczos")
        ax.add_patch(Rectangle((x0, 5.6), w, h, fill=False, ec="#555555", lw=0.5, zorder=4))
        ax.text(x0 + w / 2, 5.2, cap, ha="center", va="top", fontsize=5.0, linespacing=1.15, color="#222222")
    # column 2: who plays Habitat's role
    box(28.8, 35.4, 27.6, 8.6, "ApexNav eval. script (C0, C1)", ["steps Habitat-Sim, queries the", "perception servers once per step"], C["hab"], tf=6.1, lh=2.6, top=4.2, ls=5.8)
    box(28.8, 25, 27.6, 8.6, "Habitat ROS server (H-ROS)", ["ours: the bridge's topics from", "Habitat-Sim, for any agent"], C["hab"], tf=6.1, lh=2.6, top=4.2, ls=5.8)
    box(28.8, 2, 27.6, 19, "Bridge + evaluator (ours)", ["sensors → Habitat conventions", "executor (Sec. IV), geodesic", "success, SPL, validity counters", "frames at 4 Hz (C2) or 1 per action", "cliff and turn guards (C4-ps)"], C["gz"], lh=2.85, ls=5.8)
    # column 3: held fixed
    box(77.6, 13, 22.0, 31, "Shared in both worlds", ["agent process, unmodified:", "  ApexNav, VLFM or ASCENT", "perception servers:", "  G-DINO, YOLOv7,", "  MobileSAM, BLIP-2", "ASCENT only: Qwen2.5-7B", "  (4-bit), RAM++, D-FINE", "36 HM3D v0.2 scenes,", "  frozen 200-episode subset"], C["shared"], lh=2.85, ls=5.7)
    box(77.6, 1.2, 22.0, 8.6, "Geodesic service (host)", ["habitat-sim PathFinder,", "Habitat's success metric"], C["grey"], lh=2.6, ls=5.8, tf=6.4)
    arrow((26.0, 39.7), (28.8, 39.7)); arrow((26.0, 29.3), (28.8, 29.3)); arrow((26.0, 11.5), (28.8, 11.5))
    arrow((56.4, 41.0), (77.6, 41.0)); arrow((77.6, 38.4), (56.4, 38.4))
    ax.text(67.0, 41.7, "RGB-D, pose, detections,\nITM scores: once per step", va="bottom", **lab)
    ax.text(67.0, 37.7, "action, state handshake", va="top", **lab)
    arrow((56.4, 30.6), (77.6, 30.6)); arrow((77.6, 28.0), (56.4, 28.0))
    ax.text(67.0, 31.3, "same topics as in Gazebo", va="bottom", **lab)
    ax.text(67.0, 27.3, "same planner topics", va="top", style="italic", **lab)
    arrow((56.4, 18.0), (77.6, 18.0)); arrow((77.6, 15.0), (56.4, 15.0))
    ax.text(67.0, 18.7, "RGB-D, pose, goal\n→ agent's ROS perception\n(4 Hz or 1 per action)", va="bottom", **lab)
    ax.text(67.0, 14.2, "same planner topics", va="top", style="italic", **lab)
    arrow((56.4, 5.5), (77.6, 5.5), ls=":", color="#666666"); ax.text(67.0, 6.3, "geodesic queries", ha="center", va="bottom", fontsize=5.9, color="#666666")
    ax.text(13.2, 46.3, "differs: world and body", ha="center", fontsize=6.4, color="#1f4e79", fontweight="bold")
    ax.text(42.6, 46.3, "differs: who plays Habitat's role", ha="center", fontsize=6.4, color="#1f4e79", fontweight="bold")
    ax.text(88.6, 46.3, "held fixed", ha="center", fontsize=6.4, color="#7f6000", fontweight="bold")
    ax.set_xlim(-0.5, 100.5); ax.set_ylim(-0.5, 48)   # after imshow, which resets the limits
    save(fig, "fig1_overview")

# ============================ Fig. 3 — executor ============================
def fig3():
    EP = "logs/gz/c2_gt_00861/00861-GLAQ4DNUx5U"; KEY = "004_id0_plant"; rec = json.load(open(f"{EP}/ep_{KEY}.json")); acts = rec["actions"]
    fig = plt.figure(figsize=(W, 2.45)); G = fig.add_gridspec(1, 3, width_ratios=[1.12, 0.74, 1.34], wspace=0.36)
    # (a) contact-abort wedge: frame + action strip
    ga = G[0, 0].subgridspec(2, 1, height_ratios=[3.3, 1], hspace=0.62)
    ax = fig.add_subplot(ga[0]); ax.imshow(mpimg.imread(f"{EP}/frames_{KEY}/step_101.png")); ax.axis("off")
    ax.set_title("(a) contact-abort: a wedge", loc="left", fontsize=7.2, fontweight="bold")
    ax.text(0.02, 0.03, "step 101: free space ahead;\nbody 1–2 cm from the wall;\n25 blocked forwards, 26 contacts", transform=ax.transAxes, fontsize=5.8, color="white", bbox=dict(fc="black", alpha=0.55, lw=0, pad=1.5), va="bottom")
    ax = fig.add_subplot(ga[1]); COL = {1: "#2a9d8f", 2: "#8ecae6", 3: "#8ecae6", 4: "#b388c9", 5: "#b388c9", 0: "#000000"}
    for i, a in enumerate(acts): ax.add_patch(Rectangle((i, 0), 1, 1, fc="#d62828" if (a[0] == 1 and a[1] < 0.05) else COL.get(a[0], "#999999"), ec="none"))
    ax.set_xlim(0, len(acts)); ax.set_ylim(0, 1); ax.set_yticks([]); ax.set_xlabel("step (scene 00861, ep. 4)", labelpad=1, fontsize=6.3); ax.tick_params(axis="x", labelsize=6.2, pad=1)
    for c, lbl in [("#2a9d8f", "forward"), ("#8ecae6", "turn"), ("#b388c9", "look"), ("#d62828", "blocked")]: ax.plot([], [], "s", color=c, label=lbl, ms=4)
    ax.legend(ncol=4, loc="lower center", bbox_to_anchor=(0.5, 1.0), frameon=False, handletextpad=0.2, columnspacing=0.7, fontsize=5.9, borderaxespad=0.1)
    # (b) height following on raised bathroom floors (floor test, same three episodes)
    ax = fig.add_subplot(G[0, 1]); ax.set_title("(b) raised floors", loc="left", fontsize=7.2, fontweight="bold")
    eps = ["00800\nep 10", "00800\nep 15", "00802\nep 3"]; fixed = [27, 29, 41]; follow = [0, 1, 0]; x = np.arange(len(eps)); w = 0.38
    ax.bar(x - w / 2, fixed, w, color="#d62828", label="fixed spawn height"); ax.bar(x + w / 2, follow, w, color="#2a9d8f", label="navmesh floor height")
    for xi, v in zip(x - w / 2, fixed): ax.text(xi, v + 0.8, str(v), ha="center", va="bottom", fontsize=6.0)
    for xi, v in zip(x + w / 2, follow): ax.text(xi, v + 0.8, str(v), ha="center", va="bottom", fontsize=6.0)
    ax.set_xticks(x); ax.set_xticklabels(eps, fontsize=6.2); ax.set_ylabel("blocked forwards per episode", fontsize=6.5, labelpad=1); ax.set_ylim(0, 58); ax.grid(axis="y", alpha=0.3); ax.tick_params(labelsize=6.2)
    ax.legend(fontsize=5.8, loc="upper left", frameon=False, handlelength=1.0, handletextpad=0.3, borderaxespad=0.2); ax.spines[["top", "right"]].set_visible(False)
    # (c) the executor contract
    ax = fig.add_subplot(G[0, 2]); ax.set_xlim(0, 10); ax.set_ylim(0, 10.6); ax.axis("off"); ax.set_title("(c) executor contract (C2, C3)", loc="left", fontsize=7.2, fontweight="bold")
    def node(x, y, w, h, text, fc="#ffffff", fs=5.6): ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.12,rounding_size=0.3", fc=fc, ec="#333333", lw=0.7)); ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs, linespacing=1.15)
    def arr(p, q): ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=6, lw=0.8, color="#333333", shrinkA=0, shrinkB=0))
    node(0.25, 8.7, 9.5, 1.6, "height reference: navmesh floor under\nthe body and 0.25 / 0.45 m ahead", fc="#e8f1fa")
    arr((5, 8.58), (5, 8.08)); node(0.25, 6.6, 9.5, 1.5, "drive 0.25 m at 0.5 m/s, holding\nroll, pitch and height", fc="#ffffff")
    arr((5, 6.48), (5, 6.13)); node(0.6, 4.8, 8.8, 1.2, "contact and < 5 mm progress in 0.15 s?", fc="#fff2cc")
    arr((2.3, 4.68), (2.3, 3.88)); arr((7.7, 4.68), (7.7, 3.88)); ax.text(2.5, 4.28, "yes", fontsize=5.8, fontweight="bold", ha="left", va="center"); ax.text(7.5, 4.28, "no", fontsize=5.8, fontweight="bold", ha="right", va="center")
    node(0.25, 1.95, 4.45, 1.8, "BLOCKED: back to the\npre-action x, y, yaw;\ncounted, 0 m moved", fc="#fbe3e3")
    node(5.3, 1.95, 4.45, 1.8, "EXECUTED: full step;\ngrazing contacts\nallowed, counted", fc="#e3f5e9")
    arr((2.47, 1.83), (2.47, 1.33)); arr((7.52, 1.83), (7.52, 1.33)); node(0.25, 0.05, 9.5, 1.2, "wait for the post-action\nperception result (≤ 15 s)", fc="#f3f3f3")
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
        ks = [k for k in keys if ref[k]["category"] == c]; ax.scatter([ref[k]["spl"] for k in ks], [gzm[k] for k in ks], s=7, color=CAT[c], label=c, alpha=0.85, edgecolor="none")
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

if __name__ == "__main__":
    ALL = [fig1, fig3, fig6, fig8]; pick = sys.argv[1:]   # optional: names of the figures to redraw, e.g. fig1 fig3
    for f in [f for f in ALL if not pick or f.__name__ in pick]:
        try: f()
        except Exception as e: print(f.__name__, "FAILED:", e)
