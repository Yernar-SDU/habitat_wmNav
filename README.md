# Does It Survive Physics? — a Habitat → Gazebo transfer benchmark for zero-shot ObjectNav

This repository moves state-of-the-art zero-shot object-goal navigators (ApexNav, RA-L 2025; VLFM, ICRA 2024; ASCENT, RA-L 2026)
from the kinematic simulator Habitat into the physics simulator Gazebo Harmonic + ROS 2, on the **same HM3D scenes, the same episodes and the same metrics**,
and measures what changes. Each agent runs unmodified in both worlds through one ROS 2 topic contract; we replace only the world
(scene converter, a Habitat-equivalent cylinder robot and a wheeled TurtleBot 4, a bridge, an evaluator that plays habitat-lab's
role, and a Habitat ROS server that runs the same agent process in Habitat).

Paper draft: [`docs/paper/DRAFT_main_2026-10-14.pdf`](docs/paper/DRAFT_main_2026-10-14.pdf) (8 pages, RA-L format) and
[`docs/paper/DRAFT_supplementary_2026-10-14.pdf`](docs/paper/DRAFT_supplementary_2026-10-14.pdf). Presentation:
[`docs/presentation/Does_It_Survive_Physics_2026-10-14.pptx`](docs/presentation/Does_It_Survive_Physics_2026-10-14.pptx).

## Headline results (frozen 200-episode subset, 36 HM3D v0.2 validation scenes)

| Condition | Repeats | Success rate % | ΔSR vs Habitat [95 % CI] |
|---|---|---|---|
| Habitat C0 (ApexNav's own evaluation) | 1 (+1 repeat: 74.5) | 76.5 | reference |
| Habitat, ApexNav's ROS perception node (H-ROS) | 2 | 68.5 ± 0.7 | −8.0 [−12.8, −3.5] |
| H-ROS, planner waits for both perception results | 2 | 73.8 ± 1.1 | −2.8 [−8.0, +2.3] |
| Gazebo, contact-abort executor (naive port) | 1 | 53.5 | −23.0 [−29.5, −16.5] |
| Gazebo C2, final executor contract | 3 | 64.0 ± 1.0 | −12.5 [−17.7, −7.3] |
| C2 + exposure-matched camera | 3 | 65.2 ± 1.3 | −11.3 [−17.2, −5.7] |
| C2-hr, frames rendered by Habitat | 1 | 62.5 | −14.0 [−20.5, −7.5] |
| C2-ps, one observation per action | 3 | 72.7 ± 2.0 | −3.8 [−8.7, +1.3] |
| C2-ps, planner waits for both perception results | 3 | 72.3 ± 0.3 | −4.2 [−9.5, +0.8] |
| C3, pose from slam_toolbox | 1 | 51.5 | −25.0 [−32.5, −17.5] |

The 23-point gap of a naive port splits into **executor semantics (+10.5)**, **perception cadence (+8.7)** and a remainder of
3.8 points that is not significant and **not physics**: with the same ROS perception front end in both worlds Gazebo is level with
Habitat (+4.2 / −1.4, n.s.), although that front end alone costs 8.0 points inside Habitat (and nothing in Gazebo); rendering has no measurable effect, and estimated pose costs a further 12.5 points.

**Other agents and a wheeled body** (Gazebo C2-ps, three repeats; Habitat through the Habitat ROS server): VLFM 63.5 → 67.0 ± 0.9
(+3.5 [−2.0, +9.2]), ASCENT 68.0 → 67.5 ± 2.2 (−0.5 [−6.8, +5.8]); ApexNav on a TurtleBot 4 (wheels, gravity, cliff guards;
three fresh repeats) 60.8 ± 1.9 vs 72.7 on the cylinder (−11.8 [−17.7, −6.3]): −37.0 on the 27 episodes whose shortest path has a step
it cannot climb, −7.9 on the rest. Full tables:
`docs/paper/tables/` (generated), evidence trail: `SETUP_NOTES.md` (dated entries).

PIRLNav was planned but its released checkpoints are no longer downloadable (`gazebo_track/agents/README.md`).

## Repository layout

| Path | What |
|---|---|
| `gazebo_track/hm3d2gz/` | HM3D GLB → Gazebo model/world converter, navmesh recomputation with the agent parameters, episode metadata |
| `gazebo_track/habitatbot_description/` | Robot models: `habitatbot` (Habitat-equivalent rigid body, all cylinder runs), `turtlebot4_mast` (TurtleBot 4 + camera mast, C4-ps; `turtlebot4_mast_chase` for videos), collision-ablation variants, `habitatbot_chase` (video camera), `habitatbot_dd` (diff drive, experimental) |
| `gazebo_track/habitatbot_gz/` | `sim.launch.py` (Gazebo + spawn + ros_gz bridge + interface bridge [+ slam_toolbox]) |
| `gazebo_track/habitat_iface_bridge/` | Gazebo sensors → ApexNav's Habitat topic conventions; publish modes `continuous` (4 Hz) and `per_step` |
| `gazebo_track/objectnav_evaluator/` | Evaluator (episode reset, goal label, handshake, success/SPL), executor (contact-abort / progress contract), geodesic HTTP service |
| `gazebo_track/ros2shim/` | rclpy-compatible API over rosbridge, so conda-env Python processes can join the ROS graph |
| `gazebo_track/scripts/` | setup, downloads, perception servers, planner containers, episode runners (`run_gz_episodes.sh`, `run_gz_subset_lockstep.sh`), run drivers |
| `gazebo_track/analysis/` | record loaders, validity rules, paired statistics, `paper_tables.py` (→ `docs/paper/tables/`) |
| `gazebo_track/docker/` | `Dockerfile.ros2-jazzy` → image `apexnav-jazzy` (ROS 2 Jazzy, Gazebo Harmonic, ApexNav planner, rosbridge) |
| `gazebo_track/third_party/` | pins + patches for ApexNav, GroundingDINO, habitat-lab, yolov7 (clones are not committed) |
| `docs/paper/` | manuscript master `draft_sections.md`, figure/table generators, LaTeX build (`latex/build_tex.py`), Overleaf package `overleaf/` |
| `data/gazebo/` | frozen subsets (`subset200.json`, …) and converted episode files; worlds/models/navmeshes are generated locally |
| `logs/gz/<run>/` | per-episode records `ep_*.json` of every Gazebo run (frames are not committed); `logs/habitat_records/` the Habitat C0 records |
| `WMNavigation/`, `wmnav_plan.md` | earlier WMNav reproduction (not part of the paper) |

## Setup (tested: Ubuntu 22.04, RTX 4090 24 GB, 32 cores)

1. **Third-party code and weights** — see `gazebo_track/third_party/README.md`, then `bash gazebo_track/scripts/download_weights.sh`.
2. **Host environment** — conda env `apexnav` (Python 3.9, habitat-sim 0.3.1, ApexNav perception):
   `bash gazebo_track/scripts/setup_apexnav_host_env.sh`; check with `bash gazebo_track/scripts/verify_setup.sh`.
3. **Docker image** — `bash gazebo_track/docker/build.sh` (ROS 2 Jazzy + Gazebo Harmonic + ApexNav planner).
4. **HM3D v0.2** — request access at https://aihabitat.org/datasets/hm3d/ and download the validation GLBs
   (`bash gazebo_track/scripts/download_hm3d_glb.sh`); ObjectNav v2 episodes are in `data/objectnav_hm3d_v2/`.
5. **Convert scenes** — `bash gazebo_track/scripts/convert_all_scenes.sh` (writes `data/gazebo/{models,worlds,navmesh}`).

## Running

```bash
# services on the host
bash gazebo_track/scripts/start_vlm_servers.sh start            # GroundingDINO :12181, BLIP-2 :12182, MobileSAM :12183, YOLOv7 :12184
conda activate apexnav && python gazebo_track/objectnav_evaluator/host/geodesic_server.py --port 8765 &
# planners (one container per slot)
bash gazebo_track/scripts/run_planner_container.sh planner0 0 9090
bash gazebo_track/scripts/run_planner_container.sh planner2 2 9092
# Habitat C0 on the subset (ApexNav's own evaluation, through the shim)
bash gazebo_track/scripts/week3_driver.sh                        # see the script for the exact command line
# Gazebo C2 on the subset, two slots in lockstep (≈10 h); C2-ps: PUBLISH_MODE=per_step
bash gazebo_track/scripts/run_gz_subset_lockstep.sh c2p_subset200_r1 gt
PUBLISH_MODE=per_step bash gazebo_track/scripts/run_gz_subset_lockstep.sh c2s_subset200_r1 gt
```
Long runs are started as systemd user units (`gz-*`, see `gazebo_track/scripts/resume_week2_stack.sh`), never with `nohup`
from an interactive terminal. Any script that calls `run_gz_episodes.sh` must export the lockstep `CDDS_URI`.

### Other agents and the wheeled robot (October 2026)

Every runner takes `AGENT=apexnav|vlfm|ascent` (host process: `gazebo_track/agents/<agent>/launch.sh`; contract, setup and
deviations: `gazebo_track/agents/README.md`) and `ROBOT_MODEL=habitatbot|turtlebot4_mast`. The same agent process runs in
Habitat through `gazebo_track/habitat_iface_sim/habitat_ros_server.py` (one observation per action):

```bash
# an agent in Habitat (Habitat ROS server) on the subset, slot 3
AGENT=vlfm bash gazebo_track/scripts/run_planner_container.sh planner3 3 9093      # rosbridge only for non-ApexNav agents
SLOT=3 AGENT=vlfm bash gazebo_track/scripts/run_hab_subset.sh vlfm_hab_r1
# queues of Gazebo subset runs on one slot pair (one line per run: name + VAR=value)
systemd-run --user --unit gz-queue-vlfm --collect --working-directory=$PWD env SLOT_A=0 SLOT_B=2 \
  bash gazebo_track/scripts/gz_queue.sh gazebo_track/scripts/queues/vlfm.txt
# TurtleBot 4 with camera mast (C4-ps): wheeled worlds first (gravity, dartsim, scan-based safety floor)
~/miniconda3/envs/apexnav/bin/python gazebo_track/hm3d2gz/make_wheeled_worlds.py
systemd-run --user --unit gz-queue-main --collect --working-directory=$PWD env SLOT_A=4 SLOT_B=6 \
  bash gazebo_track/scripts/gz_queue.sh gazebo_track/scripts/queues/main.txt
# which subset episodes a non-climbing robot can drive at all
~/miniconda3/envs/apexnav/bin/python gazebo_track/analysis/path_steps.py
```

## Tables, figures and the paper

`docs/paper/make_agents.py` writes the cross-agent table (T13) and the wheeled-body table (T14) from the runs above.


```bash
~/miniconda3/envs/apexnav/bin/python gazebo_track/analysis/paper_tables.py   # docs/paper/tables/*.md, numbers.json
~/miniconda3/envs/apexnav/bin/python docs/paper/make_headline.py              # headline table + decomposition figure
python3 docs/paper/latex/build_tex.py && (cd docs/paper/latex && tectonic --keep-logs main.tex && tectonic --keep-logs supplementary.tex && python3 check_paper.py)
```
Edit the paper only in `docs/paper/draft_sections.md`; `main.tex` is generated. Details: `docs/paper/README.md`,
style rules checked by `check_paper.py`: `docs/paper/PAPER_STYLE_RULES.md`.

## Data and licences

- Our code: MIT (see `docs/paper/ARTIFACT_RELEASE.md` for the release plan).
- ApexNav and YOLOv7 are GPL-3.0; our changes to them are distributed only as patches in `gazebo_track/third_party/patches/`.
- HM3D scenes and anything converted from them (Gazebo models, worlds, navmeshes) are **not** redistributed (HM3D licence);
  regenerate them with the converter after obtaining HM3D access. Raw frame dumps and model weights are not committed.
- No API keys are needed for the reported experiments; `WMNavigation/.env` holds placeholders only.
