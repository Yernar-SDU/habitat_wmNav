#!/usr/bin/env python
"""
E-B renderer comparison: render the SAME camera poses in Habitat (habitat-sim, .basis.glb) and Gazebo (running sim container),
save side-by-side PNGs and score both images with ApexNav's perception servers (BLIP-2 ITM cosine for each HM3D label,
YOLOv7 detections). Habitat and Gazebo frames are then compared at the pixel level (SSIM, mean abs diff) and at the
perception level (cosine difference, detection agreement).

Run on the host in conda env apexnav (from the repo root) with a sim container running on ROS domain 2:
  docker run -d --name gzsim2 ... ros2 launch habitatbot_gz sim.launch.py world:=... pose_source:=gt headless:=true
  python gazebo_track/analysis/render_parity.py --scene-key GLAQ4DNUx5U --scene-id 00861-GLAQ4DNUx5U --n 12 --out logs/eb/00861
"""
import argparse, json, math, os, subprocess, sys, time
import numpy as np
os.environ.setdefault("MAGNUM_LOG", "quiet"); os.environ.setdefault("HABITAT_SIM_LOG", "quiet")
ROOT = "/home/ailab/Desktop/habitat_wmNAV/habitat_wmNav"
import habitat_sim
from PIL import Image

LABELS = ["chair", "bed", "potted plant", "toilet", "tv", "couch"]


def hab_sim(scene_glb, dataset_cfg):
    cfg = habitat_sim.SimulatorConfiguration(); cfg.scene_id = scene_glb; cfg.scene_dataset_config_file = dataset_cfg
    cfg.enable_physics = False; cfg.gpu_device_id = 0
    rgb = habitat_sim.CameraSensorSpec(); rgb.uuid = "rgb"; rgb.sensor_type = habitat_sim.SensorType.COLOR
    rgb.resolution = [480, 640]; rgb.position = [0.0, 0.88, 0.0]; rgb.hfov = 79
    agent = habitat_sim.agent.AgentConfiguration(); agent.sensor_specifications = [rgb]; agent.radius = 0.18; agent.height = 0.88
    return habitat_sim.Simulator(habitat_sim.Configuration(cfg, [agent]))


def hab_render(sim, pos_hab, yaw):
    st = habitat_sim.AgentState(); st.position = np.array(pos_hab, dtype=np.float32)
    st.rotation = np.quaternion(math.cos(yaw / 2), 0.0, math.sin(yaw / 2), 0.0)  # rotation about +Y (w, x, y, z)
    sim.get_agent(0).set_state(st)
    return sim.get_sensor_observations()["rgb"][:, :, :3]


GRAB = r'''
import sys, time, numpy as np, rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Image
rclpy.init(); n = Node("eb_grab"); got = []
n.create_subscription(Image, "/habitat/camera_rgb", lambda m: got.append(m), qos_profile_sensor_data)
t0 = time.time()
while time.time() - t0 < 4.0 and len(got) < 3: rclpy.spin_once(n, timeout_sec=0.1)
m = got[-1]; a = np.frombuffer(m.data, np.uint8).reshape(m.height, m.width, -1)[:, :, :3]
np.save(sys.argv[1], a); print("ok")
'''


def gz_render(container, world, x, y, z, yaw, out_npy_host):
    """Move the hovering robot to (x, y, z, yaw) in the Gazebo world frame and grab the bridged RGB frame.
    out_npy_host is a path under the repo; the container sees the repo at /repo."""
    q = (0.0, 0.0, math.sin(yaw / 2), math.cos(yaw / 2))
    req = f'name: "habitatbot", position {{x: {x}, y: {y}, z: {z}}}, orientation {{x: 0, y: 0, z: {q[2]}, w: {q[3]}}}'
    r1 = subprocess.run(["docker", "exec", container, "/entrypoint.sh", "gz", "service", "-s", f"/world/{world}/set_pose", "--reqtype", "gz.msgs.Pose",
                         "--reptype", "gz.msgs.Boolean", "--timeout", "3000", "--req", req], capture_output=True, text=True)
    if "true" not in r1.stdout.lower(): print("  set_pose:", (r1.stdout + r1.stderr).strip()[:120])
    time.sleep(1.2)  # let the hovering body settle and the camera publish new frames
    cont_npy = "/repo/" + os.path.relpath(os.path.abspath(out_npy_host), ROOT)
    r = subprocess.run(["docker", "exec", container, "/entrypoint.sh", "python3", "-c", GRAB, cont_npy], capture_output=True, text=True)
    if "ok" not in r.stdout: print("  grab:", (r.stdout + r.stderr).strip()[-200:]); return None
    return np.load(out_npy_host)


def ssim_gray(a, b):
    from PIL import ImageFilter
    a = np.asarray(Image.fromarray(a).convert("L"), dtype=np.float64); b = np.asarray(Image.fromarray(b).convert("L"), dtype=np.float64)
    mu_a, mu_b = a.mean(), b.mean(); va, vb = a.var(), b.var(); cov = ((a - mu_a) * (b - mu_b)).mean()
    c1, c2 = (0.01 * 255) ** 2, (0.03 * 255) ** 2
    return float(((2 * mu_a * mu_b + c1) * (2 * cov + c2)) / ((mu_a ** 2 + mu_b ** 2 + c1) * (va + vb + c2)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scene-key", required=True); ap.add_argument("--scene-id", required=True)
    ap.add_argument("--n", type=int, default=12); ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--container", default="gzsim2"); ap.add_argument("--out", required=True); ap.add_argument("--no-vlm", action="store_true")
    ap.add_argument("--poses", help="explicit ROS-frame poses 'x,y,z,yaw;x,y,z,yaw;...' (e.g. an episode's stop pose) instead of random navigable points")
    ap.add_argument("--match-brightness", action="store_true", help="also score a Gazebo render whose mean brightness is scaled to the Habitat render (isolates exposure from the ITM shift)")
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    scene_glb = f"{ROOT}/data/hm3d_v0.2/val/{a.scene_id}/{a.scene_key}.basis.glb"
    sim = hab_sim(scene_glb, f"{ROOT}/data/hm3d_v0.2/hm3d_annotated_basis.scene_dataset_config.json")
    pf = habitat_sim.PathFinder(); pf.load_nav_mesh(f"{ROOT}/data/gazebo/navmesh/{a.scene_id}.navmesh")
    rng = np.random.default_rng(a.seed)
    if not a.no_vlm:
        sys.path.insert(0, f"{ROOT}/gazebo_track/third_party/ApexNav")
        from vlm.itm.blip2itm import BLIP2ITMClient
        from vlm.detector.yolov7 import YOLOv7Client
        itm = BLIP2ITMClient(port=12182); yolo = YOLOv7Client(port=12184)
    rows = []
    fixed = None
    if a.poses:   # ROS (x, y, z, yaw) -> Habitat point (-y, z, -x); yaw is shared by both renderers
        fixed = [tuple(float(v) for v in q.split(",")) for q in a.poses.split(";") if q.strip()]
    for i in range(len(fixed) if fixed else a.n):
        if fixed:
            xr, yr, zr, yaw = fixed[i]; p = np.array([-yr, zr, -xr], dtype=np.float32)
        else:
            p = pf.get_random_navigable_point()
            while pf.distance_to_closest_obstacle(p, 2.0) < 0.5: p = pf.get_random_navigable_point()
            yaw = float(rng.uniform(-math.pi, math.pi))
        hab = hab_render(sim, p, yaw)
        x, y, z = -float(p[2]), -float(p[0]), float(p[1])
        gz = gz_render(a.container, a.scene_id, x, y, z, yaw, f"{a.out}/tmp_gz.npy")
        if gz is None: print("gazebo grab failed at", i); continue
        Image.fromarray(np.concatenate([hab, gz], axis=1)).save(f"{a.out}/pair_{i:02d}.png")
        row = dict(i=i, pos_hab=[float(v) for v in p], yaw=yaw, ssim=ssim_gray(hab, gz), mad=float(np.abs(hab.astype(int) - gz.astype(int)).mean()))
        if a.match_brightness:
            g = hab.astype(np.float64).mean() / max(1e-6, gz.astype(np.float64).mean())
            gzm = np.clip(gz.astype(np.float64) * g, 0, 255).astype(np.uint8); row["brightness_gain"] = float(g)
            row["ssim_matched"] = ssim_gray(hab, gzm); row["mad_matched"] = float(np.abs(hab.astype(int) - gzm.astype(int)).mean())
        if not a.no_vlm:
            row["cos_hab"] = {l: float(itm.cosine(hab, f"Seems like there is a {l} ahead.")) for l in LABELS}
            row["cos_gz"] = {l: float(itm.cosine(gz, f"Seems like there is a {l} ahead.")) for l in LABELS}
            if a.match_brightness:
                row["cos_gz_matched"] = {l: float(itm.cosine(gzm, f"Seems like there is a {l} ahead.")) for l in LABELS}
            try:
                dh = yolo.predict(hab); dg = yolo.predict(gz)
                row["yolo_hab"] = sorted(set(map(str, getattr(dh, "phrases", []) or []))); row["yolo_gz"] = sorted(set(map(str, getattr(dg, "phrases", []) or [])))
            except Exception as e:
                row["yolo_err"] = str(e)[:100]
        rows.append(row); print(f"{i:2d} ssim={row['ssim']:.3f} mad={row['mad']:.1f}" + (f" cos_diff_mean={np.mean([abs(row['cos_hab'][l]-row['cos_gz'][l]) for l in LABELS]):.3f}" if 'cos_hab' in row else ""))
    json.dump(rows, open(f"{a.out}/pairs.json", "w"), indent=1)
    if rows:
        print(f"n={len(rows)} SSIM mean {np.mean([r['ssim'] for r in rows]):.3f}  MAD mean {np.mean([r['mad'] for r in rows]):.1f}")
        if "cos_hab" in rows[0]:
            d = [abs(r["cos_hab"][l] - r["cos_gz"][l]) for r in rows for l in LABELS]
            ch = [r["cos_hab"][l] for r in rows for l in LABELS]; cg = [r["cos_gz"][l] for r in rows for l in LABELS]
            print(f"BLIP-2 cosine: mean |diff| {np.mean(d):.3f}, corr {np.corrcoef(ch, cg)[0,1]:.3f}, mean hab {np.mean(ch):.3f} vs gz {np.mean(cg):.3f}")
            if "cos_gz_matched" in rows[0]:
                cm = [r["cos_gz_matched"][l] for r in rows for l in LABELS]
                print(f"brightness-matched gz: mean cosine {np.mean(cm):.3f}, corr {np.corrcoef(ch, cm)[0,1]:.3f}, mean gain {np.mean([r['brightness_gain'] for r in rows]):.3f}, SSIM {np.mean([r['ssim_matched'] for r in rows]):.3f}")
    sim.close()


if __name__ == "__main__":
    main()
