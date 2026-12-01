#!/usr/bin/env python3
"""ASCENT's own habitat-lab evaluation (`python -u -m ascent.run --config-name=eval_ascent_hm3d.yaml`, Zeying-Gong/ascent @ 8f7bbf9)
on the 200-episode subset.

Runs ASCENT's unmodified `ascent.run.main` body (experiments/eval_ascent_hm3d.yaml, its AscentTrainer and Ascent_Policy) in
~/venvs/ascent (venv over conda env apexnav: python 3.9, habitat-sim 0.3.1, habitat-lab / habitat-baselines 0.3.1 = the clean
v0.3.1 clone gazebo_track/third_party/habitat-lab, the version ASCENT pins; torch 2.6). Additions, none in ASCENT's decision path:
  - native_common: the read-only `native_record` measure and the per-episode JSON records;
  - the model-server setup of the benchmark's ASCENT runs (agents/ascent): Qwen2.5-7B-Instruct 4-bit NF4 (qwen_server.py, greedy),
    ASCENT's RAM++ and D-FINE servers, and the shared GroundingDINO / BLIP-2 ITM / MobileSAM servers behind the same thin client
    adapters as agents/ascent/ascent_node.py (thresholds sent per request: GroundingDINO box 0.35 / text 0.25 = ASCENT's server
    defaults; BLIP-2 `match` = the server's ITM score; no lock files and a 10 s HTTP timeout on those clients). Identical to the
    Habitat-ROS-server (H-ROS) run, so native vs H-ROS differs only in the front end.
Hydra overrides on the command line as for `python -m ascent.run`. cwd must be the ASCENT clone (its run.py adds third_party/*
relative to cwd; weights under pretrained_weights/). Env: NATIVE_OUT, NATIVE_RUN, NATIVE_SUBSET, *_PORT (see run_native.sh).
"""
import os, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
ASCENT_ROOT = os.path.join(ROOT, "gazebo_track/third_party/ascent")
sys.path.insert(0, ASCENT_ROOT)

import numpy as np
import requests

import ascent.run as ar  # noqa: E402  ASCENT's entry module: sys.path for its third_party/*, registrations, hydra search path

sys.path.insert(0, HERE)
import native_common as nc  # noqa: E402  (registers the native_record measure; also in the env worker processes)

nc.wrap_execute_exp(ar, nc.register_measure())
nc.patch_no_semantics()

# ---------------------------------------------------------------- shared-server clients (as agents/ascent/ascent_node.py)
import model_api.server_wrapper_out as swo  # noqa: E402
import model_api.grounding_dino_out as gdo  # noqa: E402
import model_api.blip2itm_out as bio  # noqa: E402
from vlfm.vlm.detections import ObjectDetections  # noqa: E402


def _send_request(url, **kwargs):
    """ASCENT's request without its lock files and with a 10 s HTTP timeout instead of 1 s; retry for 60 s."""
    payload = {k: (swo.image_to_str(v, quality=kwargs.get("quality", 90)) if isinstance(v, np.ndarray) else v) for k, v in kwargs.items()}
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
    r = swo.send_request(self.url, image=image_numpy, caption=caption, box_threshold=0.35, text_threshold=0.25)   # ASCENT server defaults
    return ObjectDetections.from_json(r, image_source=image_numpy)


def _blip2_match(self, image, txt):
    return float(swo.send_request(self.url, image=image, txt=txt)["itm score"])   # softmax(ITM)[1], as ASCENT's server's match()


swo._send_request = _send_request
gdo.GroundingDINOClient.predict = _gdino_predict
bio.BLIP2ITMClient.match = _blip2_match

if os.environ.get("NATIVE_SMOKE_QWEN_TIMEOUT"):   # SMOKE ONLY (CPU Qwen, qwen_cpu_server.py): ASCENT's client waits 20 s per try
    import model_api.qwen25_out as qo
    _QT = float(os.environ["NATIVE_SMOKE_QWEN_TIMEOUT"])

    def _qwen_chat(self, txt):   # Qwen2_5Client.chat with a longer timeout
        try:
            return qo.send_request_vlm(self.url, timeout=_QT, txt=txt)["response"]
        except Exception as e:
            print(f"Request failed: {e}")
            return "-1"

    qo.Qwen2_5Client.chat = _qwen_chat

# ---------------------------------------------------------------- ASCENT's entry point
import hydra  # noqa: E402
from habitat.config.default_structured_configs import register_hydra_plugin  # noqa: E402
from habitat_baselines.config.default_structured_configs import HabitatBaselinesConfigPlugin  # noqa: E402


@hydra.main(version_base=None, config_path=os.path.join(ASCENT_ROOT, "experiments"), config_name="eval_ascent_hm3d.yaml")
def main(cfg):
    ar.main.__wrapped__(cfg)   # ASCENT's main body: patch_config, execute_exp


if __name__ == "__main__":
    import habitat, habitat_baselines, habitat_sim, torch
    versions = dict(habitat_lab=habitat.__version__, habitat_baselines=getattr(habitat_baselines, "__version__", "?"),
                    habitat_sim=habitat_sim.__version__, torch=torch.__version__, ascent_commit="8f7bbf9", python=sys.version.split()[0],
                    qwen="Qwen2.5-7B-Instruct 4-bit NF4 (agents/ascent/qwen_server.py)")
    nc.install("ascent", os.environ.get("NATIVE_RUN", "ascent"), os.environ["NATIVE_OUT"],
               os.environ.get("NATIVE_SUBSET", os.path.join(ROOT, "data/gazebo/subset200.json")), versions)
    register_hydra_plugin(HabitatBaselinesConfigPlugin)   # as ascent/run.py's __main__
    main()
