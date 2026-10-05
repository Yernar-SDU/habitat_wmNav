#!/usr/bin/env python3
"""Wall-test clip (chase camera): 20 head-on pushes without hold/return ("nohold": the body rides up the wall) or with the
final contract ("hold"). Inputs: logs/gz/physics_clips/walltest_<mode>/{chase/, pose.csv, pushes.csv}.
Usage (apexnav env python):  python docs/paper/make_walltest_video.py <nohold|hold> [speed]  -> docs/paper/videos/walltest_<mode>.mp4"""
import os, sys, glob, subprocess, csv
from PIL import Image, ImageDraw, ImageFont, ImageFile
ImageFile.LOAD_TRUNCATED_IMAGES = True
MODE = sys.argv[1]; SPEED = float(sys.argv[2]) if len(sys.argv) > 2 else 1.5
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); os.chdir(ROOT)
CL = f"logs/gz/physics_clips/walltest_{MODE}"; OUT = "docs/paper/videos"; os.makedirs(OUT, exist_ok=True); VW, VH = 960, 720
TITLE = {"nohold": ("Head-on wall test: progress executor WITHOUT hold or return-to-pose (intermediate executor)", "the body stops at the wall (contact sensor) and creeps millimetres per push: no tunnelling; with the low-friction body (mu 0.05) it does not ride up either"),
         "hold": ("Head-on wall test: final executor contract (C2)", "a blocked push is returned to the pre-action pose (zero creep); attitude and height are held by velocity control")}[MODE]
rows = [r for r in csv.reader(open(f"{CL}/chase/times.csv")) if r]; host = {int(r[0]): float(r[2]) for r in rows}; sim_t = {int(r[0]): float(r[1]) for r in rows}
frames = sorted(glob.glob(f"{CL}/chase/frame_*.png"))
pose = [tuple(float(v) for v in r) for r in csv.reader(open(f"{CL}/pose.csv")) if r]
push = [tuple(float(v) for v in r) for r in csv.reader(open(f"{CL}/pushes.csv")) if r]   # ta, tb, k, achieved, collided, pitch, dz
z0 = pose[0][3] if pose else 0.0; pitch0 = pose[0][5] if pose else 0.0
def pose_at(t):
    lo, hi = 0, len(pose) - 1
    while lo < hi:
        mid = (lo + hi) // 2
        if pose[mid][0] < t: lo = mid + 1
        else: hi = mid
    return pose[lo] if pose else None
def push_at(t):
    """(number of pushes finished, current push or None)"""
    done = sum(1 for p in push if p[1] <= t); cur = next((p for p in push if p[0] <= t < p[1]), None); return done, cur
try: font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 17); font_b = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 20); font_s = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 15)
except Exception: font = font_b = font_s = ImageFont.load_default()
PAD = 12; fps = 5 * SPEED; out = f"{OUT}/walltest_{MODE}.mp4"
t_start = push[0][0] if push else (host[0] if host else 0); t_stop = (push[-1][1] + 2.0) if push else float("inf")
ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{VW}x{VH}", "-framerate", str(fps), "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "22", out], stdin=subprocess.PIPE)
n = 0; s0 = None
for i, f in enumerate(frames):
    t = host.get(i, 0)
    if t < t_start - 2.0 or t > t_stop: continue
    try: im = Image.open(f).convert("RGB")
    except OSError: continue
    if im.size != (VW, VH): im = im.resize((VW, VH), Image.BILINEAR)
    if s0 is None: s0 = sim_t.get(i, 0)
    d = ImageDraw.Draw(im); done, cur = push_at(t); p = pose_at(t)
    if cur is not None: d.rectangle([0, 0, VW - 1, VH - 1], outline=(255, 40, 40), width=10); d.text((VW // 2 - 90, PAD), f"PUSH {int(cur[2])}", fill=(255, 60, 60), font=font_b)
    blocked = sum(1 for q in push if q[1] <= t and q[3] < 0.05)
    lines = [(TITLE[0], font_b), (TITLE[1], font_s),
             (f"pushes {done}/{len(push)}   blocked {blocked}" + (f"   pitch {p[5] - pitch0:+.1f}°   height {p[3] - z0:+.2f} m" if p else "") + f"   t = {sim_t.get(i, 0) - s0:5.1f} s sim   x{SPEED:g}", font)]
    y = VH - PAD - 3 * 26
    for l, fn in lines:
        d.rectangle([PAD - 6, y - 3, PAD + d.textlength(l, font=fn) + 6, y + 23], fill=(0, 0, 0)); d.text((PAD, y), l, fill="white", font=fn); y += 26
    ff.stdin.write(im.tobytes()); n += 1
ff.stdin.close(); ff.wait()
mx = max((abs(q[5] - pitch0) for q in pose if t_start <= q[0] <= t_stop), default=0); dz = max((q[3] - z0 for q in pose if t_start <= q[0] <= t_stop), default=0)
print(f"{out}: {n} frames, {n/fps:.0f} s at x{SPEED:g}; pushes={len(push)} blocked={sum(1 for q in push if q[3] < 0.05)} max|pitch|={mx:.1f} deg max dz={dz:+.2f} m")
