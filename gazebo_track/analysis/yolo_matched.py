#!/usr/bin/env python
"""E-B extension: YOLOv7 label sets on the brightness-matched Gazebo renders (offline, from the saved pair_XX.png of
render_parity.py). Writes <root>/yolo_matched.json with per-pose label sets and prints pooled agreement.
   APEXNAV_LOCKDIR=.../lockfiles_eb PYTHONPATH=gazebo_track/third_party/ApexNav python gazebo_track/analysis/yolo_matched.py logs/eb/subset20"""
import glob, json, os, sys, numpy as np
from PIL import Image
from vlm.detector.yolov7 import YOLOv7Client
root = sys.argv[1] if len(sys.argv) > 1 else "logs/eb/subset20"; yolo = YOLOv7Client(port=12184); out = []
for f in sorted(glob.glob(os.path.join(root, "*", "pairs.json"))):
    scene = os.path.basename(os.path.dirname(f))
    for p in json.load(open(f)):
        im = np.asarray(Image.open(os.path.join(os.path.dirname(f), f"pair_{p['i']:02d}.png")).convert("RGB")); w = im.shape[1] // 2
        hab, gz = im[:, :w], im[:, w:]; gzm = np.clip(gz.astype(np.float64) * p["brightness_gain"], 0, 255).astype(np.uint8)
        labs = lambda d: sorted(set(map(str, getattr(d, "phrases", []) or [])))
        yh, yg, ygm = labs(yolo.predict(hab)), labs(yolo.predict(gz)), labs(yolo.predict(gzm))
        out.append(dict(scene=scene, i=p["i"], yolo_hab=yh, yolo_gz=yg, yolo_gz_matched=ygm, yolo_hab_saved=p["yolo_hab"], yolo_gz_saved=p["yolo_gz"], gain=p["brightness_gain"]))
json.dump(out, open(os.path.join(root, "yolo_matched.json"), "w"), indent=1)
def jac(a, b): a, b = set(a), set(b); return len(a & b) / len(a | b) if (a | b) else 1.0
n = len(out); import statistics as st
print(f"{n} poses")
print(f"raw   : identical {100*st.mean(set(o['yolo_hab'])==set(o['yolo_gz']) for o in out):.1f} %, Jaccard {st.mean(jac(o['yolo_hab'], o['yolo_gz']) for o in out):.2f}  (saved run: identical {100*st.mean(set(o['yolo_hab_saved'])==set(o['yolo_gz_saved']) for o in out):.1f} %)")
print(f"matched: identical {100*st.mean(set(o['yolo_hab'])==set(o['yolo_gz_matched']) for o in out):.1f} %, Jaccard {st.mean(jac(o['yolo_hab'], o['yolo_gz_matched']) for o in out):.2f}")
print(f"re-detection consistency Habitat (saved vs now): identical {100*st.mean(set(o['yolo_hab'])==set(o['yolo_hab_saved']) for o in out):.1f} %")
cats = ["bed", "chair", "potted plant", "couch", "toilet", "tv"]
for c in cats:
    h = sum(1 for o in out if c in o["yolo_hab"]); g = sum(1 for o in out if c in o["yolo_gz"]); m = sum(1 for o in out if c in o["yolo_gz_matched"]); print(f"  target-class detections '{c}': Habitat {h}, Gazebo {g}, Gazebo matched {m}")
print(f"target-class labels present in Gazebo but not Habitat (false-positive candidates): raw {sum(1 for o in out for c in cats if c in o['yolo_gz'] and c not in o['yolo_hab'])}, matched {sum(1 for o in out for c in cats if c in o['yolo_gz_matched'] and c not in o['yolo_hab'])}; present in Habitat but not Gazebo: raw {sum(1 for o in out for c in cats if c in o['yolo_hab'] and c not in o['yolo_gz'])}, matched {sum(1 for o in out for c in cats if c in o['yolo_hab'] and c not in o['yolo_gz_matched'])}")
