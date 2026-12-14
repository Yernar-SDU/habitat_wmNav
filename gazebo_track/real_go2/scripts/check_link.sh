#!/bin/bash
# Day-1 measurement on the laptop: time per request to each VLM server through the tunnel, with ApexNav's own client code
# (vlm/server_wrapper.send_request: base64 JPEG q90), i.e. exactly what the perception node sends for one frame.
# Usage: bash check_link.sh <ApexNav dir> [n_requests]      (tunnel up; ApexNav's conda env active)
A="${1:?usage: check_link.sh <ApexNav dir> [n]}"; N="${2:-20}"
cd "$A" && python3 - "$N" <<'PY'
import sys, time, numpy as np
from vlm.server_wrapper import send_request, image_to_str
n = int(sys.argv[1]); img = np.random.default_rng(0).integers(0, 255, (480, 640, 3)).astype(np.uint8)
print(f"payload per image: {len(image_to_str(img, quality=90)) / 1e3:.0f} kB (base64 JPEG q90 of noise = worst case; camera frames are smaller)")
calls = {"GroundingDINO :12181": ("http://localhost:12181/gdino", dict(image=img, caption="chair .", box_threshold=0.35, text_threshold=0.25)),
         "BLIP-2 ITM    :12182": ("http://localhost:12182/blip2itm", dict(image=img, txt="chair")),
         "YOLOv7        :12184": ("http://localhost:12184/yolov7", dict(image=img, agnostic_nms=True, conf_thres=0.3, iou_thres=0.45))}
tot = []
for name, (url, kw) in calls.items():
    t = []
    for _ in range(n):
        t0 = time.time(); send_request(url, **kw); t.append(time.time() - t0)
    tot.append(np.median(t))
    print(f"{name}  median {1000 * np.median(t):.0f} ms   90th {1000 * np.percentile(t, 90):.0f} ms   ({n} requests)")
print(f"sum of medians (one frame, sequential, without SAM): {1000 * sum(tot):.0f} ms -> at most {1 / sum(tot):.1f} frames/s")
PY
