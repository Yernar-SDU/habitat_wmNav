#!/usr/bin/env python3
"""
ASCENT (Gong et al. 2025, "Stairway to Success"; Zeying-Gong/ascent @ 8f7bbf9, MIT) as one ROS agent process for the
Habitat->Gazebo benchmark (contract: gazebo_track/agents/README.md, handshake: agents/common/ros_agent.py).

The policy is ASCENT's own `Ascent_Policy` built from its own configuration (experiments/eval_ascent_hm3d.yaml, composed with
habitat-lab 0.3.1, the version ASCENT targets), fed with habitat-baselines TensorDicts assembled from the ROS observation:
rgb, depth normalised like habitat's DepthSensor (0.5-5 m), gps = (x, -y) and compass = yaw of the episode frame, objectgoal id.
Deviations from the paper setup, both forced by the single 24 GB GPU and both in the model servers, not in the policy:
  - Qwen2.5-7B-Instruct runs 4-bit NF4 (bitsandbytes, double quantisation, bf16 compute) instead of bf16 (servers.py);
  - GroundingDINO, MobileSAM and BLIP-2 ITM are the benchmark's shared servers (same checkpoints ASCENT downloads), reached
    through thin client adapters (thresholds sent per request; BLIP-2 'match' = the server's ITM score).
ASCENT's action ids follow habitat-lab (4 look_up, 5 look_down); the contract follows ApexNav (4 look_down, 5 look_up): mapped here.

Runs in ~/venvs/ascent (venv over conda env apexnav + transformers 4.46, bitsandbytes; see agents/README.md), cwd = the ASCENT clone.
"""
import argparse, os, sys
ASCENT = os.environ.get("ASCENT_ROOT", os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../third_party/ascent"))
ASCENT = os.path.abspath(ASCENT); os.chdir(ASCENT)
for p in ("third_party/frontier_exploration", "third_party/depth_camera_filtering", "third_party/vlfm", "."):
    sys.path.insert(0, os.path.join(ASCENT, p))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "common"))

import numpy as np
import torch
from gym.spaces import Discrete
from habitat_baselines.common.tensor_dict import TensorDict
from habitat_baselines.config.default import get_config
from habitat.config.default_structured_configs import register_hydra_plugin
from habitat_baselines.config.default_structured_configs import HabitatBaselinesConfigPlugin

# the registrations ascent/run.py performs before composing its configuration
import vlfm.measurements.traveled_stairs  # noqa: F401
import vlfm.obs_transformers.resize  # noqa: F401
import vlfm.policy.action_replay_policy  # noqa: F401
import vlfm.policy.habitat_policies  # noqa: F401
from ascent import ascent_policy, ascent_trainer  # noqa: F401

import model_api.server_wrapper_out as swo
import model_api.grounding_dino_out as gdo
import model_api.blip2itm_out as bio
from vlfm.vlm.detections import ObjectDetections
from ros_agent import spin

HM3D = ["chair", "bed", "potted plant", "toilet", "tv", "couch"]          # vlfm.policy.habitat_policies.HM3D_ID_TO_NAME
TO_CONTRACT = {0: 0, 1: 1, 2: 2, 3: 3, 4: 5, 5: 4}                          # ASCENT (habitat-lab) -> benchmark action id
MIN_DEPTH, MAX_DEPTH = 0.5, 5.0


# ---------------------------------------------------------------- client adapters for the shared servers
def _send_request(url, **kwargs):
    """ASCENT's request without its lock files (one process, one request at a time) and with a 10 s HTTP timeout instead of 1 s
    (each timeout re-sends the full image: a retry storm when the shared servers are busy); retry for 60 s."""
    import requests, time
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


swo._send_request = _send_request


def _gdino_predict(self, image_numpy, caption=""):
    r = swo.send_request(self.url, image=image_numpy, caption=caption, box_threshold=0.35, text_threshold=0.25)   # ASCENT server defaults
    return ObjectDetections.from_json(r, image_source=image_numpy)


def _blip2_match(self, image, txt):
    return float(swo.send_request(self.url, image=image, txt=txt)["itm score"])   # softmax(ITM)[1], as ASCENT's server's match()


gdo.GroundingDINOClient.predict = _gdino_predict
bio.BLIP2ITMClient.match = _blip2_match


class RosAscent:
    def __init__(self, config):
        register_hydra_plugin(HabitatBaselinesConfigPlugin)
        self.cfg = get_config(config)
        self.dev = torch.device("cuda")
        self.pol = ascent_policy.Ascent_Policy.from_config(self.cfg, None, Discrete(6))

    def step(self, o, first):
        dm = o["depth_m"]; depth = ((np.clip(dm, MIN_DEPTH, MAX_DEPTH) - MIN_DEPTH) / (MAX_DEPTH - MIN_DEPTH)).astype(np.float32)
        depth[dm <= 0] = 0.0   # no return -> habitat's 0 (below min depth)
        obs = TensorDict({
            "rgb": torch.from_numpy(o["rgb"])[None].to(self.dev),
            "depth": torch.from_numpy(depth)[None, :, :, None].to(self.dev),
            "gps": torch.tensor([[o["x"], -o["y"]]], dtype=torch.float32, device=self.dev),
            "compass": torch.tensor([[o["yaw"]]], dtype=torch.float32, device=self.dev),
            "heading": torch.tensor([[o["yaw"]]], dtype=torch.float32, device=self.dev),
            "objectgoal": torch.tensor([[HM3D.index(o["objectgoal"])]], dtype=torch.long, device=self.dev),
        })
        masks = torch.tensor([[not first]], dtype=torch.bool, device=self.dev)
        reason = None
        try:
            out = self.pol.act(obs, None, None, masks, deterministic=True)
            a = int(out.actions.flatten()[0].item())
        except StopIteration:   # ASCENT/VLFM: "Reached edge of map, stopping."
            a = 0; reason = 3
            self.pol._observations_cache = [{} for _ in range(self.pol._num_envs)]; self.pol._did_reset = [False] * self.pol._num_envs
        info = dict(action_ascent=a, steps=int(self.pol._num_steps[0]), pitch=int(self.pol._pitch_angle[0]), mode_code=None, reason_code=reason)
        return TO_CONTRACT[a], info


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="experiments/eval_ascent_hm3d.yaml")
    ap.add_argument("--log-dir", default="/tmp/ascent_agent"); ap.add_argument("--tag", default="")
    a = ap.parse_args()
    log_dir = os.path.abspath(os.path.join(os.environ.get("ORIG_CWD", os.getcwd()), a.log_dir)) if not os.path.isabs(a.log_dir) else a.log_dir
    spin("ascent_agent", RosAscent(a.config), log_dir)


if __name__ == "__main__":
    main()
