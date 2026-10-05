#!/usr/bin/env python
"""Time-lapse navigation videos from the evaluator's saved frames (every 10 steps + final) and logged poses (every ~5 steps):
each row = one run of one episode: top-down navmesh with the trajectory drawn so far (left) and the latest camera frame (right).
   ~/miniconda3/envs/apexnav/bin/python docs/paper/make_videos.py            -> docs/paper/videos/*.mp4
Clips are defined in CLIPS below (run dir, scene, episode index, label)."""
import glob, json, math, os, re, sys, numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt, matplotlib.image as mpimg, matplotlib.animation as anim
import habitat_sim
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); os.chdir(ROOT); OUT = "docs/paper/videos"; os.makedirs(OUT, exist_ok=True)
NAMES = ["stop", "move_forward", "turn_left", "turn_right", "look_down", "look_up"]

def load_clip(run_dir, scene, index):
    d = f"{run_dir}/{scene}"; rec_f = [f for f in glob.glob(f"{d}/ep_{index:03d}_*.json")]; assert rec_f, f"no record for {d} ep {index}"
    rec = json.load(open(rec_f[0])); key = rec["episode_key"]
    L = open(f"{d}/evaluator.log").read().splitlines()
    ends = [i for i, l in enumerate(L) if f"ep {key}" in l and "success=" in l]; end = ends[-1]
    start = max(i for i, l in enumerate(L[:end]) if ("success=" in l and " ep " in l) or "episodes (filter" in l or "skipping" in l)
    steps = []
    for l in L[start + 1:end]:
        m = re.search(r"step\s+(\d+) (\S+)\s+achieved ([-\d.]+) coll=(\w+).*pos=\(([-\d.]+),([-\d.]+)\) yaw=([-\d]+)", l)
        if m: steps.append(dict(step=int(m.group(1)), action=m.group(2), achieved=float(m.group(3)), coll=m.group(4) == "True", x=float(m.group(5)), y=float(m.group(6)), yaw=math.radians(float(m.group(7)))))
    frames = {int(re.search(r"step_(\d+)", f).group(1)): f for f in glob.glob(f"{d}/frames_{key}/step_*.png")}
    blocked = [a for a in rec["actions"]]  # per-step actions: [id, achieved, collided, exec, perc, plan]
    return dict(rec=rec, steps=steps, frames=frames, scene=scene, index=index, key=key)

def topdown(scene, floor_y):
    pf = habitat_sim.PathFinder(); assert pf.load_nav_mesh(f"data/gazebo/navmesh/{scene}.navmesh"); res = 0.05
    td = pf.get_topdown_view(res, floor_y + 0.1); lo = pf.get_bounds()[0]
    return td, lambda x_ros, y_ros: ((-y_ros - lo[0]) / res, (-x_ros - lo[2]) / res)   # ROS (x,y) -> Habitat (x,z) -> pixel (col,row)

def outcome(rec):
    if rec["success"]: return "SUCCESS", "#2a9d8f"
    if rec["stopped"]: return ("FALSE-POSITIVE STOP" if rec.get("expl_state") == 4 else "STOP (planner: stuck)") + (f", {rec.get('blocked_forward',0)} blocked fwd" if rec.get("blocked_forward", 0) >= 10 else ""), "#e76f51"
    return "TIMEOUT (500 steps)", "#264653"

def make_video(clips, title, out, fps=4, hold=6):
    key = clips[0]["scene"].split("-", 1)[1]; meta = json.load(open(f"data/gazebo/episodes/{key}.json"))
    ep = [e for e in meta["episodes"] if e["index"] == clips[0]["index"]][0]; td, to_px = topdown(clips[0]["scene"], ep["start_position_hab"][1])
    n = len(clips); fig, axes = plt.subplots(n, 2, figsize=(12, 4.6 * n), gridspec_kw={"width_ratios": [1, 1.35]}, squeeze=False)
    T = max(len(c["steps"]) for c in clips) + hold
    goals = [to_px(g["position_ros"][0], g["position_ros"][1]) for g in ep["goals"]]; vps = [to_px(v[0], v[1]) for g in ep["goals"] for v in g["view_points_ros"]]
    def draw(t):
        for r, c in enumerate(clips):
            k = min(t, len(c["steps"]) - 1); s = c["steps"][k]; axm, axf = axes[r]
            axm.clear(); axm.imshow(td, cmap="Greys", alpha=0.35, origin="lower"); axm.set_xticks([]); axm.set_yticks([])
            axm.plot([p[0] for p in vps], [p[1] for p in vps], ".", color="#e9c46a", ms=2); axm.plot([g[0] for g in goals], [g[1] for g in goals], "*", color="#e76f51", ms=12)
            xs = [to_px(q["x"], q["y"])[0] for q in c["steps"][:k + 1]]; ys = [to_px(q["x"], q["y"])[1] for q in c["steps"][:k + 1]]
            axm.plot(xs, ys, "-", color="#264653", lw=1.5); axm.plot(xs[0], ys[0], "o", color="#2a9d8f", ms=8)
            px, py = xs[-1], ys[-1]; axm.plot(px, py, "o", color="#d62828" if s["coll"] else "#1d3557", ms=7)
            axm.annotate("", xy=(px + 9 * math.cos(-s["yaw"] + math.pi / 2 + math.pi / 2 - math.pi / 2), py + 9 * math.sin(-s["yaw"] + math.pi / 2)), xytext=(px, py), arrowprops=dict(arrowstyle="-|>", color="#1d3557", lw=1.4))
            done = t >= len(c["steps"]); label, col = outcome(c["rec"])
            axm.set_title(f"{c['label']}\nstep {s['step']}  {s['action']}" + (f"  (blocked)" if s['action'] == 'move_forward' and s['achieved'] < 0.05 else "") + (f"   →  {label}" if done else ""), fontsize=9, color=col if done else "black", loc="left")
            fk = max([f for f in c["frames"] if f <= s["step"]] or [min(c["frames"])]); axf.clear(); axf.imshow(mpimg.imread(c["frames"][fk])); axf.set_xticks([]); axf.set_yticks([])
            axf.set_title(f"agent camera at step {fk}   ·   SPL {c['rec']['spl']:.2f}, contacts {c['rec']['collisions']}, steps {c['rec']['steps']}" if done else f"agent camera at step {fk}", fontsize=9, loc="left")
        fig.suptitle(f"{title}   —   scene {clips[0]['scene'][:5]}, episode {clips[0]['index']} ({ep['category']}), geodesic {ep['geodesic_distance']:.1f} m", fontsize=10)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    a = anim.FuncAnimation(fig, draw, frames=T, interval=1000 / fps)
    a.save(f"{OUT}/{out}.mp4", writer=anim.FFMpegWriter(fps=fps, codec="libx264", extra_args=["-pix_fmt", "yuv420p", "-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2"]), dpi=96); plt.close(fig)
    print(f"{out}.mp4: {T} frames @ {fps} fps ({T/fps:.0f} s)")

CLIPS = [
 ("wedge_vs_contract_00861_ep4", "Executor semantics: contact-abort executor wedges, final contract completes",
  [("logs/gz/c2_gt_00861", "00861-GLAQ4DNUx5U", 4, "Gazebo, contact-abort executor"), ("logs/gz/c2p_gt_00861", "00861-GLAQ4DNUx5U", 4, "Gazebo, final executor contract")]),
 ("false_positive_00823_ep6", "A Habitat-solved episode: Gazebo baseline vs exposure-matched bridge",
  [("logs/gz/c2p_subset200_r1", "00823-7MXmsvcQjpJ", 6, "Gazebo C2 (repeat 1)"), ("logs/gz/c2g_subset200_r1", "00823-7MXmsvcQjpJ", 6, "Gazebo C2, exposure-matched (repeat 1)")]),
 ("render_swap_00800_ep3", "Render swap: Gazebo renderer vs Habitat renderer, same physics and executor",
  [("logs/gz/c2p_subset200_r1", "00800-TEEsavR23oF", 3, "Gazebo C2 (Gazebo renderer)"), ("logs/gz/c2h_smoke", "00800-TEEsavR23oF", 3, "Gazebo C2-hr (Habitat renderer)")]),
]
if __name__ == "__main__":
    for out, title, specs in CLIPS:
        try:
            clips = [dict(load_clip(r, s, i), label=l) for r, s, i, l in specs]; make_video(clips, title, out)
        except Exception as e: print(f"{out}: FAILED: {e}")
