#!/usr/bin/env python3
"""VLFM's own habitat-lab evaluation (`python -m vlfm.run`, bdaiinstitute/vlfm @ 584ed56) on the 200-episode subset.

Runs VLFM's unmodified `vlfm.run.main` body (its config experiments/vlfm_objectnav_hm3d.yaml, its VLFMTrainer, its
HabitatITMPolicyV2) in conda env `vlfm_native` (python 3.9, habitat-sim 0.2.4 headless, habitat-lab / habitat-baselines
0.2.420230405, torch 1.12.1+cu113: VLFM's pins). Additions, none of them in VLFM's decision path:
  - native_common: the read-only `native_record` measure and the per-episode JSON records;
  - perception clients for the benchmark's shared servers (ApexNav's server modules, same checkpoints as VLFM: GroundingDINO
    SwinT-OGC :12181, BLIP-2 ITM :12182, MobileSAM :12183, YOLOv7-E6E :12184 = VLFM's own default ports). Those servers take
    the detector thresholds per request, so the clients send VLFM's server defaults (GroundingDINO box 0.35 / text 0.25;
    YOLOv7 conf 0.25, iou 0.45, class-aware NMS), and the transport has no lock files and a 10 s instead of 1 s HTTP timeout
    (VLFM's 1 s timeout re-sends the whole image while the shared servers are busy). Identical to agents/vlfm/vlfm_node.py,
    i.e. to the Habitat-ROS-server (H-ROS) runs.
Hydra overrides on the command line as for `python -m vlfm.run`. cwd must be the VLFM clone (VLFM asserts data/ there).
Env: NATIVE_OUT (record dir), NATIVE_RUN (run name), NATIVE_SUBSET (subset200.json).
"""
import os, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
VLFM_ROOT = os.path.join(ROOT, "gazebo_track/third_party/vlfm")
sys.path.insert(0, HERE)

import numpy as np
import requests

import native_common as nc

MEASURE_CFG = nc.register_measure()   # also runs in the env worker processes (forkserver re-imports this module)

# ---------------------------------------------------------------- shared-server clients (as agents/vlfm/vlfm_node.py)
import vlfm.vlm.server_wrapper as sw
from vlfm.vlm.detections import ObjectDetections
from vlfm.vlm.grounding_dino import GroundingDINOClient
from vlfm.vlm.yolov7 import YOLOv7Client


def _send_request(url, **kwargs):
    """VLFM's request without its lock files; 10 s HTTP timeout, retry for 60 s."""
    payload = {k: (sw.image_to_str(v, quality=kwargs.get("quality", 90)) if isinstance(v, np.ndarray) else v) for k, v in kwargs.items()}
    t0 = time.time()
    while True:
        try:
            r = requests.post(url, json=payload, timeout=10)
            if r.status_code == 200:
                return r.json()
            err = f"HTTP {r.status_code}"
        except requests.exceptions.RequestException as e:
            err = repr(e)
        if time.time() - t0 > 60:
            raise RuntimeError(f"{url}: {err}")
        time.sleep(0.2)


def _gdino_predict(self, image_numpy, caption=""):
    r = sw.send_request(self.url, image=image_numpy, caption=caption, box_threshold=0.35, text_threshold=0.25)   # VLFM GroundingDINO defaults
    return ObjectDetections.from_json(r, image_source=image_numpy)


def _yolo_predict(self, image_numpy):
    r = sw.send_request(self.url, image=image_numpy, agnostic_nms=False, conf_thres=0.25, iou_thres=0.45)       # VLFM YOLOv7.predict defaults
    return ObjectDetections.from_json(r, image_source=image_numpy)


sw._send_request = _send_request
GroundingDINOClient.predict = _gdino_predict
YOLOv7Client.predict = _yolo_predict

# ---------------------------------------------------------------- VLFM's entry point
import hydra  # noqa: E402
import vlfm.run as vr  # noqa: E402  (registers VLFM's measures, sensors, policies, trainer and its hydra search path)

nc.wrap_execute_exp(vr, MEASURE_CFG)
nc.patch_no_semantics()


@hydra.main(version_base=None, config_path=os.path.join(VLFM_ROOT, "config"), config_name="experiments/vlfm_objectnav_hm3d")
def main(cfg):
    vr.main.__wrapped__(cfg)   # VLFM's main body: data/ checks, patch_config, drop semantic_sensor, execute_exp


if __name__ == "__main__":
    import habitat, habitat_baselines, habitat_sim, torch
    versions = dict(habitat_lab=habitat.__version__, habitat_baselines=getattr(habitat_baselines, "__version__", "?"),
                    habitat_sim=habitat_sim.__version__, torch=torch.__version__, vlfm_commit="584ed56", python=sys.version.split()[0])
    nc.install("vlfm", os.environ.get("NATIVE_RUN", "vlfm"), os.environ["NATIVE_OUT"],
               os.environ.get("NATIVE_SUBSET", os.path.join(ROOT, "data/gazebo/subset200.json")), versions)
    main()
