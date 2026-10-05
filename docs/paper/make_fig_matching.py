#!/usr/bin/env python
"""Fig. 2 — scene and episode matching: (left) top-down navmesh of scene 00861 with one episode's start, goal objects and view points;
(right) three identical poses rendered in Habitat (left half) and Gazebo (right half) from the E-B study (logs/eb/00861/pair_*.png).
   ~/miniconda3/envs/apexnav/bin/python docs/paper/make_fig_matching.py"""
import json, os, numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt, matplotlib.image as mpimg
def suptitle(fig, *a, **k):
    return None if os.environ.get("NOTITLE") else fig.suptitle(*a, **k)

import habitat_sim
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); os.chdir(ROOT); OUT = os.environ.get("FIGDIR", "docs/paper/figures"); PRINT = bool(os.environ.get("PRINT")); SFX = "_print" if PRINT else ""
SC = "00861-GLAQ4DNUx5U"; KEY = "GLAQ4DNUx5U"; EP = 0
pf = habitat_sim.PathFinder(); assert pf.load_nav_mesh(f"data/gazebo/navmesh/{SC}.navmesh")
meta = json.load(open(f"data/gazebo/episodes/{KEY}.json")); ep = meta["episodes"][EP]; h = ep["start_position_hab"][1]
res = 0.05; td = pf.get_topdown_view(res, h + 0.1)   # bool array [z, x] at the episode floor height
lo = pf.get_bounds()[0]
def to_px(p): return (p[0] - lo[0]) / res, (p[2] - lo[2]) / res   # Habitat (x, y, z): x -> column, z -> row
pairs = json.load(open("logs/eb/00861/pairs.json")); pick = [0, 3, 8]
fig = plt.figure(figsize=(7.1, 2.6) if PRINT else (12.5, 4.6)); gs = fig.add_gridspec(3, 2, width_ratios=[1.15, 1.6], hspace=0.06, wspace=0.05)
ax = fig.add_subplot(gs[:, 0]); ax.imshow(td, cmap="Greys", alpha=0.35, origin="lower"); ax.set_title(f"scene {SC[:5]}, episode {ep['episode_id']} ({ep['category']}): navmesh at the start floor", fontsize=7)
sx, sz = to_px(ep["start_position_hab"]); ax.plot(sx, sz, "o", color="#2a9d8f", ms=9, label="start"); ax.annotate("", xy=(sx + 12 * np.cos(-ep["start_yaw_ros"] + np.pi / 2), sz + 12 * np.sin(-ep["start_yaw_ros"] + np.pi / 2)), xytext=(sx, sz), arrowprops=dict(arrowstyle="-|>", color="#2a9d8f", lw=1.5))
for gi, g in enumerate(ep["goals"]):
    vp = np.array([to_px(v) for v in g["view_points_hab"]]); ax.plot(vp[:, 0], vp[:, 1], ".", color="#e9c46a", ms=3, label="goal view points" if gi == 0 else None)
    gx, gz = to_px(g["position_hab"]); ax.plot(gx, gz, "*", color="#e76f51", ms=11, label="goal object instances" if gi == 0 else None)
OFF = {0: (5, 6), 3: (5, 5), 8: (5, -12)}
for i in pick:
    p = pairs[i]; px, pz = to_px(p["pos_hab"]); ax.plot(px, pz, "s", color="#264653", ms=5); ax.text(px + OFF.get(i, (4, 4))[0], pz + OFF.get(i, (4, 4))[1], f"pose {i}", fontsize=6.3, color="#264653", bbox=dict(fc="white", alpha=0.75, lw=0, pad=0.5))
ax.plot([], [], "s", color="#264653", label="poses rendered at right"); ax.legend(fontsize=6.3, loc="upper center", bbox_to_anchor=(0.5, -0.09), ncol=2, frameon=False, handletextpad=0.3, columnspacing=1.0); ax.set_xticks([]); ax.set_yticks([])
ax.set_xlabel(f"geodesic start→goal {ep['geodesic_distance']:.1f} m, identical in both simulators", fontsize=6.3, labelpad=2)
for r, i in enumerate(pick):
    a = fig.add_subplot(gs[r, 1]); a.imshow(mpimg.imread(f"logs/eb/00861/pair_{i:02d}.png")); a.axis("off")
    a.text(0.01, 0.95, f"pose {i}: Habitat | Gazebo, SSIM {pairs[i]['ssim']:.2f}", transform=a.transAxes, fontsize=6.3, va="top", color="white", bbox=dict(fc="black", alpha=0.5, lw=0, pad=1))
suptitle(fig, "Fig. 2 — The same scene, episodes and poses in both simulators", fontsize=9.5, y=0.99)
fig.savefig(f"{OUT}/fig2_matching{SFX}.png", dpi=165, bbox_inches="tight"); fig.savefig(f"{OUT}/fig2_matching{SFX}.pdf", bbox_inches="tight"); print("fig2 written", td.shape)
