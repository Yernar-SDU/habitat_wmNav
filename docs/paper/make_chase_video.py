#!/usr/bin/env python3
"""Third-person "physics evidence" clip from a chase-camera recording (gazebo_track/scripts/physics_clips_driver.sh):
chase frames (up to 30 Hz) + robot-camera inset (live 10 Hz stream when recorded, green flash = image handed to the agent) + live counters (step, contacts, blocked forwards, body pitch and height) + a red
frame flash on every contact. Usage (apexnav env python):  python docs/paper/make_chase_video.py <clip name> [speed]
  -> docs/paper/videos/physics_<name>.mp4 ; clip names and titles are in TITLES below."""
import os, sys, json, glob, subprocess, csv, re, math
from PIL import Image, ImageDraw, ImageFont, ImageFile
ImageFile.LOAD_TRUNCATED_IMAGES = True

NAME = sys.argv[1]; SPEED = float(sys.argv[2]) if len(sys.argv) > 2 else 2.0
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); os.chdir(ROOT)
CL = f"logs/gz/physics_clips/{NAME}"; RUN = glob.glob(f"logs/gz/clip_{NAME}/*/")[0].rstrip("/")
OUT = "docs/paper/videos"; os.makedirs(OUT, exist_ok=True); VW, VH = 960, 720
TITLES = {"wedge": ("Contact-abort executor (ablation)", "one grazing contact, then every MOVE_FORWARD is vetoed: the robot is wedged"),
          "rideup": ("Progress blocking WITHOUT the attitude/height hold (ablation)", "return-to-pre-action-pose alone keeps the body upright here (max pitch 1.4 deg over 67 blocked forwards); the ride-up needs both switches off, see the wall-test clip"),
          "final": ("Final executor (condition C2)", "grazing contacts allowed and counted; a blocked move returns to the pre-action pose; height follows the navmesh floor"),
          "wedge2": ("Contact-abort executor (ablation)", "the same episode as the next clip: after the first grazing contact every MOVE_FORWARD is vetoed and the robot is wedged"),
          "wedge3": ("Contact-abort executor (ablation)", "after the first grazing contact every MOVE_FORWARD is vetoed and the robot is wedged"),
          "wedge3pair": ("Final executor (condition C2), same episode as the wedge clip", "a blocked move returns to the pre-action pose and the planner continues; grazing contacts are counted, not fatal"),
          "wedge2pair": ("Final executor (condition C2), same episode as the wedge clip", "a blocked move returns to the pre-action pose and the planner continues; grazing contacts are counted, not fatal"),
          "tb4_bed": ("TurtleBot 4 with camera mast (condition C4-ps)", "real wheels and gravity, one observation per action; ApexNav drives it through the same ROS interface as in Habitat"),
          "tb4_toilet": ("TurtleBot 4 with camera mast (condition C4-ps)", "the episode that once tipped down the stairs (before the footprint cliff guard); here it finds the toilet upright"),
          "tb4_chair": ("TurtleBot 4 with camera mast (condition C4-ps)", "longer exploration in a second scene; the camera is the same sensor at 0.88 m as on the cylinder robot")}
title, subtitle = TITLES.get(NAME, (NAME, ""))
rec_path = sorted(glob.glob(f"{RUN}/ep_*.json"))[0]; rec = json.load(open(rec_path)); eid = os.path.basename(rec_path)[3:-5]
scene = rec["scene"].split("/")[2][:5]; acts = rec["actions"]; NAMES = ["stop", "forward", "turn_left", "turn_right", "look_down", "look_up"]
pngs = sorted(glob.glob(f"{RUN}/frames_{eid}/step_*.png")); png_t = {os.path.getmtime(p): p for p in pngs}; png_times = sorted(png_t)
rows = [r for r in csv.reader(open(f"{CL}/chase/times.csv")) if r]; host = {int(r[0]): float(r[2]) for r in rows}; sim_t = {int(r[0]): float(r[1]) for r in rows}
frames = sorted(glob.glob(f"{CL}/chase/frame_*.png") + glob.glob(f"{CL}/chase/frame_*.jpg"))
def _cam(dirname):   # (host time, path) of a recorded camera stream, if the clip has one
    f = f"{CL}/{dirname}/times.csv"
    if not os.path.exists(f): return []
    files = {int(os.path.basename(p)[6:11]): p for p in glob.glob(f"{CL}/{dirname}/frame_*.*")}
    return sorted((float(r[2]), files[int(r[0])]) for r in csv.reader(open(f)) if r and int(r[0]) in files)
robotcam = _cam("robotcam")     # the robot's raw camera at its own 10 Hz
agentobs = _cam("agentobs")     # the images the agent received: one per action (+ the first one at the episode start)
pose = [(float(r[0]), float(r[1]), float(r[2]), float(r[3]), float(r[4]), float(r[5]), float(r[6])) for r in csv.reader(open(f"{CL}/pose.csv")) if r]
log = open(f"{RUN}/evaluator.log").read()
LOG = [(float(m.group(1)), int(m.group(2))) for m in re.finditer(r"\[INFO\] \[(\d+\.\d+)\] \[objectnav_evaluator\]: step +(\d+) ", log)]
t_end = max((float(m.group(1)) for m in re.finditer(r"\[INFO\] \[(\d+\.\d+)\] \[objectnav_evaluator\]: ep ", log)), default=LOG[-1][0] if LOG else 0)
LOG.append((t_end, len(acts)))
def step_at(t):
    if not LOG or t <= LOG[0][0]: return LOG[0][1] if LOG else 0
    for a, b in zip(LOG, LOG[1:]):
        if a[0] <= t <= b[0]: return int(round(a[1] + (t - a[0]) / max(b[0] - a[0], 1e-6) * (b[1] - a[1])))
    return LOG[-1][1]
def pose_at(t):
    lo, hi = 0, len(pose) - 1
    while lo < hi:
        mid = (lo + hi) // 2
        if pose[mid][0] < t: lo = mid + 1
        else: hi = mid
    return pose[lo] if pose else None
# height reference: the pose at the episode's first step (the sim starts the robot at another episode's start, possibly on another
# storey, and the evaluator then moves it to this episode's start)
t_ep0 = LOG[0][0] if LOG else (pose[0][0] if pose else 0.0)
z0 = pose_at(t_ep0)[3] if pose else 0.0
ep_pose = [q for q in pose if q[0] >= t_ep0] or pose
def png_at(t):
    k = -1
    for i, st in enumerate(png_times):
        if st <= t: k = i
    return png_t[png_times[k]] if k >= 0 else None
try: font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 17); font_b = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 20); font_s = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 15)
except Exception: font = font_b = font_s = ImageFont.load_default()
# playback rate from the MEASURED capture rate (the saver's target rate is a maximum: 5 Hz delivered 3.9 Hz, so "x2" was x2.5)
t_first, t_last = host[int(rows[0][0])], host[int(rows[-1][0])]
cap_hz = (len(rows) - 1) / max(t_last - t_first, 1e-6) if len(rows) > 1 else 5.0
INS = (VW // 3, (VW // 3) * 3 // 4); PAD = 12; fps = cap_hz * SPEED; out = f"{OUT}/physics_{NAME}.mp4"
ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{VW}x{VH}", "-framerate", str(fps), "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "22", out], stdin=subprocess.PIPE)
# start 2 s before the episode's first step: earlier frames show the robot at the simulator's spawn pose (another episode's start,
# possibly another storey) before the evaluator moves it to this episode's start
i0 = next((i for i in range(len(frames)) if host.get(i, 0) >= t_ep0 - 2.0), 0)
n_written = 0; s0 = sim_t.get(i0, sim_t[0] if sim_t else 0)
for i, f in enumerate(frames):
    if i < i0: continue
    try: im = Image.open(f).convert("RGB")
    except OSError: continue
    if im.size != (VW, VH): im = im.resize((VW, VH), Image.BILINEAR)
    t = host.get(i, 0); d = ImageDraw.Draw(im)
    k = min(max(sum(1 for tt, _ in agentobs if tt <= t) - 1, 0), len(acts)) if agentobs else min(step_at(t), len(acts))
    contacts = sum(1 for a in acts[:k] if a[2]); blocked = sum(1 for a in acts[:k] if a[0] == 1 and a[1] < 0.05)
    cur = acts[k - 1] if 0 < k <= len(acts) else None; aname = NAMES[cur[0]] if cur else "start"
    if cur and cur[2]: d.rectangle([0, 0, VW - 1, VH - 1], outline=(255, 40, 40), width=10)   # contact during the current action
    if cur and cur[0] == 1 and cur[1] < 0.05: d.text((VW // 2 - 60, PAD), "BLOCKED", fill=(255, 60, 60), font=font_b)
    p = pose_at(t)
    if robotcam:   # live robot camera; green flash when an image is handed to the agent
        ins_p = next((q for tt, q in reversed(robotcam) if tt <= t), None)
        obs_t = [tt for tt, _ in agentobs if tt <= t]
        flash = bool(obs_t) and t - obs_t[-1] < 0.5
    else:
        ins_p = png_at(t); flash = False
    if ins_p:
        ins = Image.open(ins_p).convert("RGB").resize(INS); im.paste(ins, (VW - INS[0] - PAD, PAD))
        d.rectangle([VW - INS[0] - PAD - 3, PAD - 3, VW - PAD + 3, PAD + INS[1] + 3], outline=(60, 220, 90) if flash else "white", width=6 if flash else 2)
        d.text((VW - INS[0] - PAD + 6, PAD + 4), "robot camera (live)" if robotcam else "robot camera", fill="white", font=font_s)
        if flash: d.text((VW - INS[0] - PAD + 6, PAD + INS[1] - 22), "image sent to the agent", fill=(90, 240, 120), font=font_s)
    lines = [(f"{title}  —  HM3D scene {scene}, find a {rec['category'].replace('_', ' ')}", font_b), (subtitle, font_s),
             (f"step {k}/{len(acts)}   {aname}   contacts {contacts}   blocked forwards {blocked}" + (f"   pitch {p[5]:+.1f}°   height {p[3] - z0:+.2f} m" if p else "") + f"   t = {sim_t.get(i, s0) - s0:5.1f} s sim   x{SPEED:g}", font)]
    y = VH - PAD - 3 * 26
    for l, fn in lines:
        d.rectangle([PAD - 6, y - 3, PAD + d.textlength(l, font=fn) + 6, y + 23], fill=(0, 0, 0)); d.text((PAD, y), l, fill="white", font=fn); y += 26
    if t >= t_end - 0.5:
        msg = f"SUCCESS  (SPL {rec['spl']:.2f})" if rec["success"] else (f"FAILED: {rec.get('expl_result') or 'no success'}" if rec.get("stopped") else "FAILED: step budget / wedged")
        d.rectangle([PAD - 6, PAD - 4, PAD + d.textlength(msg, font=font_b) + 6, PAD + 24], fill=(0, 110, 60) if rec["success"] else (150, 30, 30)); d.text((PAD, PAD), msg, fill="white", font=font_b)
    ff.stdin.write(im.tobytes()); n_written += 1
ff.stdin.close(); ff.wait()
print(f"{out}: {n_written} frames at {fps:.1f} fps (capture {cap_hz:.1f} Hz), {n_written/fps:.0f} s at x{SPEED:g}; success={rec['success']} steps={len(acts)} contacts={rec['collisions']} blocked={sum(1 for a in acts if a[0]==1 and a[1]<0.05)}"
      + (f" max|pitch|={max(abs(q[5]) for q in ep_pose):.1f}° max dz={max(q[3]-z0 for q in ep_pose):+.2f} m" if pose else ""))
