#!/usr/bin/env python3
"""Bird's-eye video of one Gazebo episode: top-down camera frames (logs/gz/birdseye/frames<EP>/, 5 Hz, saved by
gazebo_track/scripts/save_image_topic.py) with the robot's own camera as an inset and a caption with the episode state.
Usage (apexnav env python: PIL + numpy):  python docs/paper/make_birdseye_video.py 14 [speed]   -> docs/paper/videos/birdseye_00861_ep14.mp4
speed: playback speed-up (default 2: 5 Hz frames played at 10 fps)."""
import os, sys, json, glob, subprocess, csv, re, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFile
ImageFile.LOAD_TRUNCATED_IMAGES = True   # the last frame is cut off when the container is removed mid-write

EP = int(sys.argv[1]); SPEED = float(sys.argv[2]) if len(sys.argv) > 2 else 2.0
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); os.chdir(ROOT)
SC = "00861-GLAQ4DNUx5U"; FR = f"logs/gz/birdseye/frames{EP}"; RUN = f"logs/gz/birdseye_00861_ep{EP}/{SC}"
OUT = "docs/paper/videos"; os.makedirs(OUT, exist_ok=True); VW, VH = 960, 720
rec_path = sorted(glob.glob(f"{RUN}/ep_{EP:03d}_*.json"))[0]; rec = json.load(open(rec_path)); eid = os.path.basename(rec_path)[3:-5]
steps_png = sorted(glob.glob(f"{RUN}/frames_{eid}/step_*.png")); png_t = {os.path.getmtime(p): p for p in steps_png}; png_times = sorted(png_t)
rows = [r for r in csv.reader(open(f"{FR}/times.csv")) if r]
host = {int(r[0]): float(r[2]) for r in rows}    # frame index -> host wall time (the evaluator log carries the same clock)
sim_t = {int(r[0]): float(r[1]) for r in rows}   # frame index -> simulation time (the caption clock)
frames = sorted(glob.glob(f"{FR}/frame_*.png"))
# per-step trajectory from the evaluator log (one line every 5 steps: time, step, action, pose) plus the final pose
log = open(f"{RUN}/evaluator.log").read()
LOG = [(float(m.group(1)), int(m.group(2)), m.group(3), float(m.group(4)), float(m.group(5)), float(m.group(6)))
       for m in re.finditer(r"\[INFO\] \[(\d+\.\d+)\] \[objectnav_evaluator\]: step +(\d+) (\S+) .*?pos=\(([-\d.]+),([-\d.]+)\) yaw=([-\d.]+)", log)]
t_end = max((float(m.group(1)) for m in re.finditer(r"\[INFO\] \[(\d+\.\d+)\] \[objectnav_evaluator\]: ep ", log)), default=LOG[-1][0])
fp = rec["final_pose_ros"]; LOG.append((t_end, len(rec["actions"]), "stop" if rec["stopped"] else "end", fp[0], fp[1], math.degrees(fp[3]) if abs(fp[3]) < 7 else fp[3]))
ep_meta = json.load(open("data/gazebo/episodes/GLAQ4DNUx5U.json"))["episodes"][EP]; floor_z = ep_meta["start_position_ros"][2]
goals_here = [g for g in ep_meta["goals"] if abs(g["view_points_ros"][0][2] - floor_z) < 0.5]   # goal instances on the episode floor
# top-down camera: at (CX, CY), ALT above the floor, looking straight down; image right = -y_world, image down = -x_world (verified against the robot)
CAMS = {14: (-3.65, 4.65), 8: (-4.15, 4.90)}; CX, CY = CAMS[EP]; ALT = 10.6; FPX = 640 / math.tan(0.6); SC_IMG = VW / 1280
def px(x, y): return ((640 + FPX * (CY - y) / ALT) * SC_IMG, (480 + FPX * (CX - x) / ALT) * SC_IMG)
try: font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 17); font_b = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 20)
except Exception: font = font_b = ImageFont.load_default()
acts = rec["actions"]; NAMES = ["stop", "forward", "turn_left", "turn_right", "look_down", "look_up"]
t0 = host[0] if host else 0; s0 = sim_t[0] if sim_t else 0
def state_at(t):
    """(step, action name, x, y, yaw deg) interpolated between the logged steps around host time t"""
    if t <= LOG[0][0]: a = LOG[0]; return a[1], a[2], a[3], a[4], a[5]
    for a, b in zip(LOG, LOG[1:]):
        if a[0] <= t <= b[0]:
            f = (t - a[0]) / max(b[0] - a[0], 1e-6); return int(round(a[1] + f * (b[1] - a[1]))), b[2], a[3] + f * (b[3] - a[3]), a[4] + f * (b[4] - a[4]), b[5]
    a = LOG[-1]; return a[1], a[2], a[3], a[4], a[5]
def png_at(t):
    k = 0
    for i, st in enumerate(png_times):
        if st <= t: k = i
    return png_t[png_times[k]] if png_times else None
W0, H0 = VW, VH; INS = (W0 // 3, (W0 // 3) * 3 // 4); PAD = 12
fps = 5 * SPEED; out = f"{OUT}/birdseye_00861_ep{EP}.mp4"
ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{VW}x{VH}", "-framerate", str(fps), "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "22", out], stdin=subprocess.PIPE)
TRAIL = (255, 210, 0); ROBOT = (255, 60, 60); GOAL = (0, 200, 120); START = (80, 160, 255); ins_side = "right"
for i, f in enumerate(frames):
    try: im = Image.open(f).convert("RGB").resize((VW, VH), Image.BILINEAR)
    except OSError: continue
    t = host.get(i, t0); step, aname, x, y, yaw = state_at(t); d = ImageDraw.Draw(im)
    # goal instances on this floor: view points as a faint cloud, the object as a green diamond
    for g in goals_here:
        for vp in g["view_points_ros"][::4]:
            u, v = px(vp[0], vp[1]); d.ellipse([u - 1.5, v - 1.5, u + 1.5, v + 1.5], fill=GOAL)
        u, v = px(g["position_ros"][0], g["position_ros"][1]); d.polygon([(u, v - 11), (u + 11, v), (u, v + 11), (u - 11, v)], fill=GOAL, outline="white")
    # trail so far (logged poses up to t, then the interpolated current pose), start marker, robot marker with heading
    pts = [px(a[3], a[4]) for a in LOG if a[0] <= t] + [px(x, y)]
    if len(pts) > 1: d.line(pts, fill=TRAIL, width=4)
    su, sv = px(*ep_meta["start_position_ros"][:2]); d.ellipse([su - 7, sv - 7, su + 7, sv + 7], outline=START, width=3)
    u, v = px(x, y); yr = math.radians(yaw); hu, hv = px(x + 0.6 * math.cos(yr), y + 0.6 * math.sin(yr))
    d.line([(u, v), (hu, hv)], fill=ROBOT, width=3); d.ellipse([u - 14, v - 14, u + 14, v + 14], outline=ROBOT, width=3)   # ring, so the robot itself stays visible inside it
    ins_p = png_at(t)
    # the inset moves to the other top corner when the robot (or its trail end) would be hidden under it (hysteresis: switch only on overlap)
    ix = W0 - INS[0] - PAD if ins_side == "right" else PAD
    if ix <= u + 40 and u - 40 <= ix + INS[0] and v - 40 <= PAD + INS[1]:
        ins_side = "left" if ins_side == "right" else "right"; ix = W0 - INS[0] - PAD if ins_side == "right" else PAD
    if ins_p:
        ins = Image.open(ins_p).convert("RGB").resize(INS); im.paste(ins, (ix, PAD)); d.rectangle([ix - 2, PAD - 2, ix + INS[0] + 2, PAD + INS[1] + 2], outline="white", width=2)
        d.text((ix + 6, PAD + 4), "robot camera", fill="white", font=font)
    blocked = sum(1 for a in acts[:step] if a[0] == 1 and a[1] < 0.05)
    lines = [f"Gazebo Harmonic, HM3D scene 00861 (ep. {EP}): find a {rec['category'].replace('_', ' ')}",
             f"step {min(step, len(acts))}/{len(acts)}   {aname}   blocked forwards {blocked}   contacts {rec.get('collisions', 0)}   t = {sim_t.get(i, s0) - s0:5.1f} s sim   x{SPEED:.0f}"]
    yy = H0 - 2 * 27 - PAD
    for j, l in enumerate(lines):
        d.rectangle([PAD - 6, yy - 4, PAD + d.textlength(l, font=font_b if j == 0 else font) + 6, yy + 24], fill=(0, 0, 0)); d.text((PAD, yy), l, fill="white", font=font_b if j == 0 else font); yy += 27
    if t >= t_end - 0.5:
        msg = f"SUCCESS  (SPL {rec['spl']:.2f})" if rec["success"] else f"FAILED: stopped {rec['distance_to_goal']:.1f} m from the goal"
        by = PAD if ins_side == "right" else PAD + INS[1] + 12; d.rectangle([PAD - 6, by - 4, PAD + d.textlength(msg, font=font_b) + 6, by + 24], fill=(0, 110, 60) if rec["success"] else (150, 30, 30)); d.text((PAD, by), msg, fill="white", font=font_b)
    legend = [(TRAIL, "path"), (ROBOT, "robot"), (START, "start"), (GOAL, "goal + view points")]; lx = PAD
    for col, name in legend:
        d.rectangle([lx, H0 - 2 * 27 - PAD - 30, lx + 14, H0 - 2 * 27 - PAD - 16], fill=col); d.text((lx + 19, H0 - 2 * 27 - PAD - 34), name, fill="white", font=font); lx += 19 + d.textlength(name, font=font) + 16
    ff.stdin.write(im.tobytes())
ff.stdin.close(); ff.wait()
print(f"{out}: {len(frames)} frames, {len(frames)/fps:.0f} s at x{SPEED:.0f}, success={rec['success']}, spl={rec['spl']:.2f}, steps={len(acts)}")
