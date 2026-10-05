#!/usr/bin/env python
"""Fig. 1 — system overview: one ApexNav planner process serves Habitat (C0/C1) and Gazebo (C2/C3) through one ROS 2 topic
contract. Pure matplotlib drawing (no data). Output docs/paper/figures/fig1_overview.{png,pdf}.
   ~/miniconda3/envs/apexnav/bin/python docs/paper/make_fig_overview.py"""
import os, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
def suptitle(fig, *a, **k):
    return None if os.environ.get("NOTITLE") else fig.suptitle(*a, **k)

from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); OUT = os.environ.get("FIGDIR", os.path.join(ROOT, "docs/paper/figures")); os.makedirs(OUT, exist_ok=True)

fig, ax = plt.subplots(figsize=(13, 6.2)); ax.set_xlim(0, 130); ax.set_ylim(0, 60); ax.axis("off")
C = dict(hab="#cfe3f3", gz="#d9ead3", shared="#fff2cc", grey="#f0f0f0", edge="#333333")

def box(x, y, w, h, title, lines=(), fc="#ffffff", ts=9.5, ls=7.8, lh=3.0):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.3,rounding_size=1.0", fc=fc, ec=C["edge"], lw=1.0))
    ax.text(x + w / 2, y + h - 1.6, title, ha="center", va="top", fontsize=ts, fontweight="bold")
    for i, l in enumerate(lines): ax.text(x + 1.5, y + h - 5.4 - lh * i, l, ha="left", va="top", fontsize=ls)

def arrow(p, q, style="-|>", ls="-", lw=1.1, color="#333333"):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle=style, mutation_scale=11, lw=lw, ls=ls, color=color, shrinkA=1, shrinkB=1))

# column 1: worlds -------------------------------------------------------------------------------
box(2, 33, 34, 23, "Habitat-Sim   (C0, C1)", ["kinematic cylinder on the navmesh", "MOVE_FORWARD = 0.25 m teleport", "sliding off (C0) / on (C1)",
                                              "noiseless GPS + compass", "renders the HM3D scan"], fc=C["hab"])
box(2, 4, 34, 23, "Gazebo Harmonic   (C2, C3)", ["HM3D scan → static Z-up world,", "  decimated collision mesh (≈37 k faces)", "HabitatBot: rigid body r 0.18 m, 0.10–0.88 m,",
                                                 "  velocity control, contact sensor, tilt joint", "zero gravity; height ← navmesh floor"], fc=C["gz"])
# column 2: who plays Habitat's role ----------------------------------------------------------------
box(41, 33, 34, 23, "ApexNav's own Habitat evaluation", ["unmodified (+ 60 s handshake watchdog)", "steps the simulator, applies the success", "  rule, writes record.txt",
                                                          "perception runs in-process on the render"], fc=C["hab"])
box(41, 4, 34, 23, "Bridge + evaluator   (ours)", ["bridge: Gazebo sensors → Habitat conventions", "  (depth / 5 m, episode-relative pose)", "evaluator: reset, label, handshake, executor (§4),",
                                                    "  geodesic success, SPL, validity counters,", "  per-step execution / perception / planning times"], fc=C["gz"])
# column 3: shared -------------------------------------------------------------------------------
box(94, 22, 34, 34, "Shared — identical in both worlds", ["ApexNav ROS 2 planner", "  one binary, one container image;", "  frontier map, target-centric fusion,", "  discrete actions + STOP",
                                                           "Perception servers: GroundingDINO,", "  YOLOv7, MobileSAM, BLIP-2 ITM", "LLM priors pre-generated (no online LLM)",
                                                           "Scenes: 36 HM3D v0.2 houses", "Episodes: frozen 200-episode subset", "Protocol: 0.25 m / 30° / ±30° tilt,", "  500 steps, success ≤ 0.2 m geodesic"], fc=C["shared"], lh=2.75)
box(94, 4, 34, 13, "Geodesic service (host)", ["habitat-sim PathFinder on the navmesh", "recomputed with the agent parameters:", "the same success metric in both worlds"], fc=C["grey"])

# arrows world -> protocol node
arrow((36, 44.5), (41, 44.5)); arrow((36, 15.5), (41, 15.5))
# protocol nodes <-> shared planner: one contract, drawn as a bus in the gap x = 75..94
for y0 in (44.5, 15.5):
    arrow((75, y0 + 2.5), (94, y0 + 2.5 + (0 if y0 > 30 else 14)))        # sensors up to the planner
    arrow((94, y0 - 1.0 + (0 if y0 > 30 else 14)), (75, y0 - 1.0))        # actions back
ax.text(84.5, 51.2, "/habitat/camera_rgb, camera_depth,\nodom, sensor_pose; /detector/label", ha="center", va="bottom", fontsize=7, color="#1f4e79")
ax.text(84.5, 40.8, "/habitat/plan_action (Int32),\n/habitat/state handshake", ha="center", va="top", fontsize=7, color="#1f4e79")
ax.text(84.5, 25.3, "same topics, same types,\nsame handshake", ha="center", va="center", fontsize=7.5, style="italic", color="#1f4e79")
arrow((75, 6.5), (94, 8.5), ls=":", color="#666666"); ax.text(84.5, 5.0, "geodesic queries", ha="center", va="top", fontsize=7, color="#666666")
# headers
ax.text(19, 58.6, "differs: world and motion model", ha="center", fontsize=8.8, color="#1f4e79", fontweight="bold")
ax.text(58, 58.6, "differs: who plays Habitat's role", ha="center", fontsize=8.8, color="#1f4e79", fontweight="bold")
ax.text(111, 58.6, "held fixed", ha="center", fontsize=8.8, color="#7f6000", fontweight="bold")
fig.tight_layout(); fig.savefig(f"{OUT}/fig1_overview.png", dpi=170); fig.savefig(f"{OUT}/fig1_overview.pdf"); print("fig1 written")
