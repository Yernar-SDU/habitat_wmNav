# Agents

Every agent is one host process that joins the benchmark through ROS 2 (via `gazebo_track/ros2shim` → rosbridge on
`9090+SLOT`), so the *same process* runs in Habitat (`habitat_iface_sim/habitat_ros_server.py`) and in Gazebo
(`habitat_iface_bridge` + `objectnav_evaluator`). The runners pick the agent with `AGENT=<name>`:

```bash
AGENT=vlfm bash gazebo_track/scripts/run_planner_container.sh planner3 3 9093      # rosbridge only (ApexNav: + its planner)
SLOT=3 AGENT=vlfm bash gazebo_track/scripts/run_hab_episodes.sh 00800-TEEsavR23oF smoke 3,9,10          # Habitat
SLOT=0 AGENT=vlfm PUBLISH_MODE=per_step BLOCK_MODE=progress \
  bash gazebo_track/scripts/run_gz_episodes.sh 00800-TEEsavR23oF TEEsavR23oF smoke gt 3,9,10              # Gazebo
```

Each agent directory has `launch.sh start <slot> <tag> <log> | stop <tag>`; `tag` is unique per concurrent instance
(`slot$SLOT` in Gazebo, `hslot$SLOT` in Habitat).

## Topic contract

| direction | topic | type | meaning |
|---|---|---|---|
| in | `/habitat/camera_rgb` | Image rgb8 640×480 | camera 0.88 m above the robot base, HFoV 79° |
| in | `/habitat/camera_depth` | Image 32FC1 | `clip(d, 0, 5) / 5` |
| in | `/habitat/odom` | Odometry | episode frame (x forward, y left at the start, yaw CCW) = Habitat GPS+compass |
| in | `/habitat/sensor_pose` | Odometry | camera pose (ApexNav's habitat2ros formula, includes the tilt) |
| in | `/habitat/state` | Int32 | 0 READY, 1 ACTION_EXEC, 2 ACTION_FINISH, 3 EPISODE_FINISH |
| in | `/detector/label` | String | target: chair, bed, potted plant, toilet, tv, couch |
| in | `/move_base_simple/goal` | PoseStamped | episode trigger (repeated each second until the first action) |
| in | `/evaluator/episode_origin` | PoseStamped | new episode (world pose of the start) |
| out | `/habitat/plan_action` | Int32 | 0 stop, 1 forward 0.25 m, 2/3 turn left/right 30°, 4/5 look down/up 30° |
| out | `/ros/state` | Int32 | ApexNav FSM codes; 1 WAIT_TRIGGER when idle |
| out | `/agent/observed` | Int32 | heartbeat after each processed observation (the evaluators' sync wait) |
| out | `/ros/expl_state`, `/ros/expl_result` | Int32 | agent-specific diagnostics stored in each episode record |

Handshake: the evaluator publishes READY and one observation, then the trigger; the agent answers with one action;
afterwards each step is ACTION_EXEC → executed → one post-action observation (`PUBLISH_MODE=per_step`) → the agent's
heartbeat → ACTION_FINISH → next action. One action per observation, as in Habitat.

## ApexNav (`apexnav/`)

ApexNav's planner runs in the `planner$SLOT` container; `launch.sh` starts its ROS perception node
(`real_world_test_habitat.py`, unmodified) in conda env `apexnav`.

## VLFM (`vlfm/`)

[VLFM](https://github.com/bdaiinstitute/vlfm) (Yokoyama et al., ICRA 2024) at commit `584ed56`, MIT licence, cloned into
`gazebo_track/third_party/vlfm` (not committed). `vlfm_node.py` runs VLFM's own HM3D policy (`ITMPolicyV2` with the
behaviour of its `HabitatMixin`) without habitat-lab:

- the settings of `config/experiments/vlfm_objectnav_hm3d.yaml` (VLFMConfig defaults; depth 0.5–5 m), the 360° initial spin,
  its depth filtering and camera model;
- frontiers from its own depth obstacle map (`compute_frontiers=True`); VLFM's HM3D evaluation does the same, because
  `BaseObjectNavPolicy` defaults it to True and `from_config` never overrides it;
- its released PointNav weights (discrete 4-action HM3D policy) in VLFM's habitat-free `PointNavResNetNet(discrete_actions=True)`
  with a categorical head, argmax as in VLFM;
- its detectors through the shared perception servers (same models as VLFM: YOLOv7-E6E, GroundingDINO SwinT-OGC, MobileSAM,
  BLIP-2 ITM), with VLFM's thresholds sent per request.

Setup (once):

```bash
git clone https://github.com/bdaiinstitute/vlfm gazebo_track/third_party/vlfm && git -C gazebo_track/third_party/vlfm checkout 584ed56
# PointNav weights: data/pointnav_weights.pth from the VLFM repository's data/ folder
~/miniconda3/envs/apexnav/bin/python -m venv --system-site-packages ~/venvs/vlfm
~/venvs/vlfm/bin/pip install --no-deps git+https://github.com/naokiyokoyama/frontier_exploration.git \
                                       git+https://github.com/naokiyokoyama/depth_camera_filtering
PYTHONPATH=gazebo_track/third_party/vlfm ~/miniconda3/envs/apexnav/bin/python gazebo_track/agents/vlfm/export_pointnav_sd.py \
  gazebo_track/third_party/vlfm/data/pointnav_weights.pth      # bare state_dict, loadable without habitat-lab
```

Checks (2026-10-06): a direct habitat-sim loop (no ROS) and the ROS agent through the Habitat server give the same
trajectory on 00800 episode 3 (bed, 94 steps, success); 2 of 3 smoke episodes succeed in both.

## ASCENT (`ascent/`)

[ASCENT](https://github.com/Zeying-Gong/ascent) (Gong et al. 2025, "Stairway to Success") at commit `8f7bbf9`, MIT licence, cloned
with its submodules into `gazebo_track/third_party/ascent`. `ascent_node.py` builds ASCENT's own `Ascent_Policy` from its own
`experiments/eval_ascent_hm3d.yaml` (habitat-lab 0.3.1, the version ASCENT targets) and feeds it habitat-baselines TensorDicts made
from the ROS observation. Checked: the policy builds with ASCENT's HM3D settings (500 steps, LLM top-3 frontiers within 3 m, 30°
tilt, camera 0.88 m, depth 0.5–5 m, HFoV 79°, 640 px).

Two deviations, both in the model servers and forced by one 24 GB GPU: Qwen2.5-7B-Instruct runs 4-bit NF4 (`qwen_server.py`;
5.4 GB instead of ~15 GB, ~2 s per decision, greedy as in ASCENT), and GroundingDINO / MobileSAM / BLIP-2 ITM are the benchmark's
shared servers (same checkpoints) behind thin client adapters. ASCENT's own RAM++ and D-FINE servers run unchanged
(`servers.sh`). Action ids 4/5 are swapped (habitat-lab: 4 look_up; the contract: 4 look_down).

Setup (once):

```bash
~/miniconda3/envs/apexnav/bin/python -m venv --system-site-packages ~/venvs/ascent
~/venvs/ascent/bin/pip install "transformers==4.46.3" "bitsandbytes>=0.43" faster_coco_eval calflops "supervision==0.25.1" openpyxl gdown huggingface_hub
cd gazebo_track/third_party/ascent && mkdir -p pretrained_weights && cd pretrained_weights
curl -LO https://github.com/Peterande/storage/releases/download/dfinev1.0/dfine_x_obj2coco.pth
curl -LO http://places2.csail.mit.edu/models_places365/resnet50_places365.pth.tar
~/venvs/ascent/bin/gdown 1U0dS44DIPZ22nTjw0RfO431zV-lMPcvv -O rednet_semmap_mp3d_40.pth
~/venvs/ascent/bin/python -c "from huggingface_hub import hf_hub_download as d, snapshot_download as s; \
  d('xinyu1205/recognize-anything-plus-model', 'ram_plus_swin_large_14m.pth', local_dir='.'); s('Qwen/Qwen2.5-7B-Instruct', local_dir='Qwen2.5-7b')"
```

`TORCH_FORCE_NO_WEIGHTS_ONLY_LOAD=1` is set by the launchers: ASCENT was written for torch 2.1 and loads pickled checkpoints.

## PIRLNav — not available

The released PIRLNav checkpoints (`objectnav_rl_ft_hd.ckpt`, `objectnav_il_hd.ckpt`, and the OVRL encoder
`omnidata_DINO_02.pth`) were hosted only on `habitat-on-web.s3.amazonaws.com`, which returns 404 since at least 2026-10-06.
Ram81/pirlnav issue #11 reports the broken links with no maintainer reply or mirror, so the agent cannot be run as published.
