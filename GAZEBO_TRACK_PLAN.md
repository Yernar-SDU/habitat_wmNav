# Gazebo track plan — Scope S1: Habitat → Gazebo transfer study of VLM ObjectNav

Companion to `wmnav_plan.md`, `SETUP_NOTES.md` and `RESEARCH_SCOPES_GAZEBO.md`. Written 2026-09-14.
Decisions taken with the user on 2026-09-14 are in §0. Everything else is the plan to execute them.

---

## 0. Decisions (2026-09-14)

| Item | Decision | Consequence |
|---|---|---|
| Platform | **Ubuntu 24.04 + ROS 2 Jazzy + Gazebo Harmonic inside Docker**; Habitat, WMNav and vLLM stay on the 22.04 host | ApexNav's `ros2-jazzy` branch runs unmodified; both Jazzy and Harmonic are LTS to 2028–29; DDS over `--network host` connects host and container |
| Anchor method | **ApexNav first**, then WMNav, then VLFM if time allows | ApexNav already speaks ROS and has a `/cmd_vel` path; the Gazebo port is an adapter, not a rewrite (§2) |
| Robot | **Generic diff-drive "HabitatBot"** matching the Habitat agent: radius 0.18 m, camera at 0.88 m, 640×480, 79° HFoV, tilt joint | Maximum protocol parity; no real-robot spot check in Paper 1 |
| Models | **Local only**: ApexNav's open perception stack + its pre-generated LLM answers (or Ollama Qwen3-8B); WMNav on Qwen2.5-VL-7B via host vLLM; Gemini only for the one reference reproduction already planned | Zero API cost, reproducible, no rate limits during sweeps |
| Deadline | **IROS 2027**, assumed 1 March 2027 (verify when the CfP is out) | 24 weeks from 14 Sep 2026; internal freeze 12 Feb 2027 |

Why ApexNav before WMNav (evidence gathered 2026-09-14):

- ApexNav's *Habitat* evaluation already runs through ROS: `habitat2ros/habitat_publisher.py` publishes `/habitat/camera_rgb`, `/habitat/camera_depth` (raw depth image, passthrough), `/habitat/odom` and `/habitat/sensor_pose` (camera pose, z += 0.88) in frame `world` with child `base_link`; the C++ planner (`exploration_manager`) consumes them; discrete actions return on `/habitat/plan_action` (Int32) with a `/habitat/state` handshake (ACTION_EXEC / ACTION_FINISH / EPISODE_FINISH). The target category is latched on `/detector/label`; perception publishes `/detector/clouds_with_scores`, `/blip2/cosine_score`, `/detector/confidence_threshold`.
- A velocity-control variant exists (`habitat_vel_control.py`): the planner's MPC publishes `/cmd_vel` (Twist) and Habitat integrates it at 30 Hz with `step_filter` (i.e. *with sliding*). `real_world_test_example/` is the same perception node fed by real topics. So Gazebo only has to provide the five `/habitat/*` topics and consume `/cmd_vel`.
- Standard protocol: discrete 0.25 m / 30°, `look_up`/`look_down` ±30°, 500 steps, habitat-lab success/SPL/soft_spl/distance_to_goal. Directly comparable to the literature. WMNav's 40 polar macro-steps are the outlier.
- `ros2-jazzy` branch (community port by romaster93, 2026-02-10): colcon/ament, rclcpp/rclpy, Python launch files, tf2; conda env `apexnav_ros2` on Python 3.12; folders `habitat2ros/`, `real_world_test_example/`, `src/exploration_manager` present. Not the official release → reproduce Habitat numbers with it first (gate G1).
- Perception is fully open (BLIP-2 via lavis, GroundingDINO, YOLOv7, MobileSAM as Flask servers on ports 12181–12184); LLM answers are pre-generated in `llm/answers/`.
- WMNav stays second because it is the lab's own reproduction and hosts the S2 log-odds fix, and because its motion model is the riskiest thing to test: `simWrapper._move_forward` teleports along the ray in 10 sub-steps with `pathfinder.try_step` and `allow_slide: true` (config line 31). But its reproduction is at SR 48.7 / SPL 19.3 (Qwen-3B, 649/1000 episodes, sweep dead since 2026-09-11) versus 72.2 / 33.3 in the paper; the resume plan in `SETUP_NOTES.md` must land before WMNav can be a transfer baseline.

---

## 1. What the paper measures (unchanged from `RESEARCH_SCOPES_GAZEBO.md`)

C1. First physics-grounded evaluation of VLM ObjectNav on **matched scenes and episodes**, with the Habitat-to-Gazebo correlation per method.
C2. Decomposition of the transfer drop into **rendering, pose, dynamics/collision (incl. sliding) and latency**.
C3. A **log-odds curiosity map with gated goal approach** (S2) that is the most drift-robust memory and reaches 72.2 SR at ≥ 34.9 SPL on HM3D v0.2 in Habitat.

---

## 2. Architecture

```
HOST (Ubuntu 22.04)                         CONTAINER apexnav-jazzy (Ubuntu 24.04, ROS 2 Jazzy, Gazebo Harmonic)
─────────────────────────────────           ──────────────────────────────────────────────────────────────────────
conda wmnav  : Habitat runs, WMNav agent    gz sim (headless, ogre2/EGL) ── HabitatBot ── ros_gz_bridge
conda vllm   : Qwen2.5-VL-7B  :8000  ◀──────  wmnav_ros2 node (HTTP)          │  /model/habitatbot/pose, /camera/*, /scan, /odom, /cmd_vel
VLM servers  : GroundingDINO :12181 ◀──────  ApexNav perception node (HTTP)   ▼
               BLIP-2 :12182, SAM :12183,   habitat_iface_bridge  ──▶ /habitat/camera_rgb, /habitat/camera_depth,
               YOLOv7 :12184 (shared)                                 /habitat/odom, /habitat/sensor_pose  (frame world → base_link)
data/        : HM3D glb, episodes,          pose source switch: GT | slam_toolbox | GT + drift model
               converted worlds (bind mount) discrete_executor ◀── /habitat/plan_action (Int32) / handshake /habitat/state
                                             (0.25 m, 30°, look ±30°, polar (r,θ) for WMNav)  ──▶ /cmd_vel
habitat_sim PathFinder (geodesic eval) ◀──── objectnav_evaluator: spawns robot, latches /detector/label, counts
                                             step-equivalents, detects STOP, writes per-episode JSON
```

Container flags: `--gpus all -e NVIDIA_DRIVER_CAPABILITIES=all` (EGL rendering needs `graphics`), `--network host --ipc host --shm-size 8g`, `-e ROS_DOMAIN_ID=<n> -e GZ_PARTITION=<n>` per parallel instance, `--memory 28g --memory-swap 28g`, `--cpuset-cpus` pinned (P-cores 0–15 for Gazebo+planner, E-cores 16–31 for the host Habitat instances, as in the resume plan), `-v /tmp/.X11-unix -e DISPLAY` only for debugging with the GUI.

Base image: `osrf/ros:jazzy-desktop-full` + `ros-jazzy-ros-gz` (Harmonic) + `ros-jazzy-slam-toolbox` + `libarmadillo-dev libompl-dev` + OSQP 0.6.3 / OSQP-Eigen 0.8.1 from source + Miniforge with `apexnav_environment.yaml` (habitat-sim 0.3.1 bullet, Python 3.12 on the Jazzy branch) + torch cu124 + lavis + GroundingDINO + ApexNav `ros2-jazzy` built with `colcon build`. Weights (`yolov7-e6e.pt`, `groundingdino_swint_ogc.pth`, `mobile_sam.pt`, BLIP-2 via lavis cache) live in a bind-mounted volume.

**Coordinate convention.** ApexNav's bridge maps Habitat (Y-up) to ROS (Z-up) as `p_ros = (−p_h.z, −p_h.x, p_h.y)`, yaw = compass. The scene converter applies **the same transform** to meshes, start poses, goal positions and view points, so episode metadata and world geometry agree with the planner's frame. Evaluation transforms the robot's ground-truth pose back to Habitat coordinates for geodesic queries.

**Topic contract** (what Gazebo must provide, identical to what Habitat provides today):

| Topic | Type | Notes |
|---|---|---|
| `/habitat/camera_rgb` | sensor_msgs/Image rgb8 640×480 | same stamp as depth (ApexNav syncs with `slop=0.01`, drops pairs > 100 ms apart) |
| `/habitat/camera_depth` | sensor_msgs/Image 32FC1, **normalized depth in [0,1]** | Habitat publishes `depth / 5.0` (`normalize_depth: true`, `max_depth: 5.0`); the planner (`map_ros.cpp`) converts 32FC1 with factor 65535 and rescales by `depth_filter_maxdist` 4.99, so the Gazebo bridge must publish `min(d, 5.0) / 5.0`, never metres. Intrinsics fixed in the planner launch: fx 388.19, fy 422.05, cx 320, cy 240 |
| `/habitat/odom` | nav_msgs/Odometry, `world`→`base_link` | from the selected pose source; yaw only |
| `/habitat/sensor_pose` | nav_msgs/Odometry | base pose + (0,0,0.88) + tilt-joint pitch, ApexNav's rotation composition |
| `/detector/label` | std_msgs/String, transient-local | episode category, published by the evaluator |
| `/cmd_vel` | geometry_msgs/Twist | consumed by gz DiffDrive (velocity mode) or produced by the discrete executor |
| `/habitat/plan_action`, `/habitat/state` | Int32 | discrete mode handshake, reproduced verbatim |

---

## 3. Scene pipeline (critical path): HM3D → Gazebo

Inputs
- `hm3d_val_glb_v0.2` (4 GB, **uncompressed textures**) via `python -m habitat_sim.utils.datasets_download --uids hm3d_val_glb_v0.2 --username <token-id> --password <token-secret> --data-path data/`. The on-disk `.basis.glb` files use Basis Universal textures that break Blender/trimesh import (habitat-sim issue 662); do not use them for conversion.
- Credential-free `hm3d_example_glb` (3 scenes) to start today.
- Optional `hm3d_val_semantic_annots_v0.2` (2 GB) for object masks in the renderer A/B; goal positions and view points come from the episode file, so it is not required for evaluation.

Per-scene steps (`gazebo_track/hm3d2gz/convert_scene.py`, Python with trimesh + pygltflib; Blender headless as fallback for texture edge cases — install `blender` via apt/snap only if needed):
1. Load GLB, apply the axis transform of §2, write the visual mesh as GLB (textures kept) into `models/<scene>/meshes/`.
2. Collision: the scene is a **static** model, so a decimated triangle mesh (~200k faces) works as `<collision><mesh>` directly; no convex decomposition (which is what times out in SDFormat 1.11). Robot collision is a cylinder r = 0.18 m, h = 0.88 m.
3. Materials: HM3D textures carry baked lighting and Habitat renders them flat. Emit an **unlit** material variant (no shading) as default and a **lit PBR** variant for the renderer A/B. Add one ambient light; no shadows.
4. `model.sdf` + `world.sdf`: static scene model, physics engine DART (default) with 4 ms step, `real_time_factor 0` (run as fast as compute allows; the evaluator uses sim time), sensors system with `ogre2`, `--headless-rendering`.
5. `episode_meta.json`: transformed start poses/rotations, goal object positions, all view points, navmesh path, floor height at start. Validate: spawn probe at 20 navmesh points, no contact at spawn, raycast floor within 5 cm of navmesh height.
6. Camera parity check: render Habitat and Gazebo from the same pose; report SSIM and the VLM's per-view PredictVLM score agreement (this becomes experiment E-B).

Gate: three example scenes converted and driven with teleop by end of W2; all scenes of the 200-episode subset (~20 scenes) by end of W4; all 36 v0.2 val scenes by end of W6.

---

## 4. HabitatBot

| Property | Value | Source |
|---|---|---|
| Base | differential drive, cylinder r 0.18 m, mass ~20 kg | Habitat agent radius (WMNav.yaml `agent_radius: 0.18`) |
| Height | 0.88 m mast | `agent_height: 0.88`, ApexNav `z += 0.88` |
| RGB-D camera | 640×480, HFoV 79°, depth 32FC1, range 0.0–5.0 m | WMNav.yaml `fov: 79`, `img_width/height`; ApexNav `max_depth: 5.0` |
| Camera tilt | revolute joint, position-controlled: 0° default; ±30° for ApexNav `look_up/down`; −14.3° (−0.25 rad) fixed for WMNav | WMNav.yaml `pitch: -0.25` |
| Depth noise | off by default; optional Gaussian/Redwood-like plugin for a robustness condition | Gervet 2023 caution |
| 2D LiDAR | 360°, 12 m, 0.30 m height; **only** feeds slam_toolbox, never the agents | pose-source realism |
| Contact sensor | on base link; counts collisions and stuck events (no progress for 5 s under non-zero command) | metrics |
| Odometry | gz OdometryPublisher with optional noise; ground truth from `/model/habitatbot/pose` | pose sources |
| Limits | v ≤ 0.5 m/s, ω ≤ 1.0 rad/s (ApexNav MPC limits still to be read from the planner params in W1) | dynamics condition |
| Plugins | gz-sim DiffDrive, JointPositionController, Sensors, Contact, OdometryPublisher; `ros_gz_bridge` for images, camera_info, scan, odom, pose, clock, cmd_vel | Harmonic |

No sliding: physics contacts stop the robot. That is the intended difference from Habitat's `try_step`.

**Engine findings (2026-09-14) and the resulting two robot variants.** On Gazebo Harmonic, `dartsim` segfaults on the static HM3D
triangle mesh (also at 37k faces); classic `bullet` has no usable joint velocity control; `bullet-featherstone` loads the mesh but
ignores collision `<pose>` offsets inside a link and drove both wheels the same way under a turn command. Therefore:
- `habitatbot` (used for C2/C3, discrete protocol): a **single gravity-free body** (world `<gravity>0 0 0</gravity>`) moved by
  `gz-sim-velocity-control-system`, hovering at navmesh height exactly like Habitat's kinematic agent, blocked by walls through
  physics contacts (wall test: 4 × 0.25 m, then 0.05 m + contact, further pushes 0.000 m — no tunnelling). Contact sensor and
  camera tilt joint work. This is "Habitat's motion model inside Gazebo's collision world", which is precisely what C2/C3 need.
- `habitatbot_dd` (diff-drive, wheels, casters) is kept for the dynamics conditions C4/C5, which now depend on either fixing
  featherstone joint velocity control (check gz-physics version / joint axis conventions) or making `dartsim` accept a
  primitive-decomposed collision (boxes/convex pieces instead of one trimesh). Open item; C4/C5 are not blocked for ApexNav's
  velocity-control mode conceptually, only for wheel-level realism.

---

## 5. Protocol nodes

`habitat_iface_bridge` — republishes gz topics as the `/habitat/*` contract with identical stamps for RGB and depth; pose source = `gt` | `slam` | `gt_drift` (random-walk yaw bias + per-metre translation noise, calibrated in W4 to slam_toolbox residuals in these scenes).

`discrete_executor` — implements Habitat's discrete actions closed-loop on odometry: `move_forward` = 0.25 m at 0.4 m/s, stop early on contact; `turn_left/right` = 30°; `look_up/down` = ±30° tilt; `stop` = terminal. Replies with the `/habitat/state` handshake. Also exposes the WMNav primitive: `polar(r, θ)` = rotate θ, drive r with the same contact stop, report achieved displacement. Counts **step-equivalents** (translation/0.25 m + rotation/30°) so velocity-mode runs get a comparable 500-step budget.

`objectnav_evaluator` — loads `episode_meta.json` and the episode file; spawns/resets HabitatBot at the start pose; latches `/detector/label`; runs until STOP or budget; success = STOP called **and** geodesic distance (host `habitat_sim.PathFinder` on the scene navmesh, robot pose transformed back to Habitat frame, snapped to the navmesh within 0.2 m) to the nearest goal view point ≤ `success_distance` = **0.2 m** (ApexNav's config; Habitat's default is 0.1 m — state this in the paper, and report both); secondary success = Euclidean distance to any goal object ≤ 1.0 m. Records SR, SPL (geodesic shortest path from `info.geodesic_distance`), SoftSPL, DTG, collisions, stuck events, sim time, wall time, decisions, VLM calls, Success weighted by Completion Time. Writes one JSON per episode in a layout the existing WMNav aggregator can read.

---

## 6. Conditions (the decomposition design)

| Cond. | Simulator | Executor | Pose | Sliding | Rendering | Isolates |
|---|---|---|---|---|---|---|
| C0 | Habitat | discrete (ApexNav) / polar teleport (WMNav) | GT | as published: **ApexNav off** (`allow_sliding: false` in its eval config), **WMNav on** (`allow_slide: true`) | Habitat | reference |
| C1 | Habitat | same | GT | flipped: ApexNav **on**, WMNav **off** | Habitat | sliding exploit alone (Kadian 2020); note ApexNav's velocity-control config turns sliding back **on** |
| C2 | Gazebo | discrete executor | GT | off (physics) | unlit HM3D textures | renderer + contact physics. **Collision-model sub-ablation** (added 15 Sep after two "stuck" failures): decimated 200k-face vs full 408k-face collision mesh (`_fullcol`), and body ground clearance 0.10 m vs 0.20 m (`habitatbot_c20`, = Habitat `agent_max_climb`) |
| C3 | Gazebo | discrete executor | slam_toolbox | off | unlit | + pose error |
| C4 | Gazebo | velocity (ApexNav MPC / WMNav polar drive) | GT | off | unlit | + dynamics/control |
| C5 | Gazebo | velocity | slam_toolbox | off | unlit | full realism |
| C6 | Gazebo | velocity, **asynchronous** stepping (robot keeps executing while the VLM thinks) | slam_toolbox | off | unlit | + latency (WMNav; ApexNav is already real-time) |
| E-B | both | none (static poses) | GT | n/a | Habitat vs Gazebo unlit vs lit | renderer alone, at the VLM-output level |

Methods: ApexNav (C0–C5), WMNav (C0–C6), WMNav + log-odds map (C0–C6), VLFM (C0, C2, C3, C5 if time), Nav2 frontier heuristic (C2–C5, sanity floor). Episodes: fixed 200-episode subset of HM3D v0.2 val, stratified by scene (~20 scenes) and the six categories, chosen once in W4 and frozen. Habitat-side headline numbers use the full 1000 episodes.

Statistics: paired comparisons on identical episodes (McNemar for SR, Wilcoxon for SPL), bootstrap 95% CIs, Habitat-to-Gazebo correlation (SRCC) across methods per condition. WMNav variants: 3 seeds (vLLM is not bit-deterministic); ApexNav: 2 repeats to measure repeatability (perception is deterministic, LLM answers are fixed).

**Protocol amendments (15 Sep 2026, from the first C2 runs on scene 00861):**
- *Repeats are mandatory for every Gazebo condition, ApexNav included.* The ROS planner runs on real-time FSM timers, so identical episodes diverge between runs (eps 3–4: both failed in one run, both succeeded in the repeat). Use ≥3 repeats per condition on the 200-episode subset and report per-episode agreement; single-run per-episode attributions are not admissible.
- *Discrete executor semantics (C2/C3) are fixed as follows* (`objectnav_evaluator/executor.py`, `block_mode=progress`): a MOVE_FORWARD completes if the body keeps progressing (grazing contacts allowed, counted as collisions); if a contact coincides with a stall (< 5 mm in 0.15 s) the move is *blocked* and the body is driven back to its pre-action pose (x, y, yaw) — Habitat's `allow_sliding=false` semantics ("a blocked move changes nothing"). The hovering body holds roll/pitch by velocity control and its height follows the navmesh floor under/ahead of the robot (Habitat's upright cylinder riding the navmesh height; without this, 10 cm raised floors block the robot — found 15 Sep on scenes 00800/00802). The original abort-on-first-contact executor ("contact mode") is kept as an ablation: it produced permanent "blocked in every heading" wedges after a single grazing contact and is the reason the first C2 numbers cannot be compared with C0.
- *Collision model sub-ablation stays* (decimated 37k-face vs full 408k-face mesh; body radius 0.18 vs 0.23 = navmesh inflation; clearance 0.10 vs 0.20) but is evaluated with repeats and the progress executor only.
- *Validity filters*: episodes with a frozen RGB stream (`rgb_distinct < 0.3·steps`) or quarantined records are excluded by `analysis/aggregate.py` and `pair.py`; `analysis/repeats.py` gives the cross-run table.

---

## 7. Compute

- Per Gazebo episode: ApexNav ≈ 3–8 min (perception ~3 Hz BLIP-2, planner real-time); WMNav ≈ 5–10 min (6 rotations, 3 VLM calls per decision at ~1 s on Qwen-7B, up to 1.7 m drive). Estimates; measure in W3.
- ApexNav sweep: 5 conditions × 200 episodes × 2 repeats ≈ 2000 episodes ≈ 170 h single-instance ≈ **2.5–3 days on 3 parallel containers**. WMNav (2 variants × 7 conditions × 200 × 3 seeds) ≈ 8400 episodes ≈ 1000 h ≈ **14 days on 3 containers** — too much; trim to C0, C1, C2, C3, C5, C6 with 3 seeds only for C0/C5/C6 → ≈ 4 days.
- GPU: one shared set of ApexNav VLM servers on the host (~6–8 GB) + vLLM Qwen-7B (~16 GB) do not fit together with headroom → run ApexNav and WMNav sweeps **sequentially**, not concurrently. Gazebo rendering per container ~1 GB.
- CPU: Gazebo + planner ≈ 3–4 cores per container; 3 containers on P-cores; host Habitat instances on E-cores. Memory caps per container (28 GB) prevent a repeat of the 2026-09-11 OOM.

---

## 8. Timeline (24 weeks, 14 Sep 2026 → 28 Feb 2027)

| Week | Dates | Gazebo track | Habitat track (existing plan) | Gate |
|---|---|---|---|---|
| W1 ✅ (G0 passed 14 Sep; G2 passed 14 Sep) | Sep 14–20 | Reboot, hold nvidia packages; docker group; nvidia-container-toolkit; build `apexnav-jazzy` image; ApexNav Habitat smoke episode in container; download `hm3d_val_glb_v0.2` + example glb; converter prototype on example scenes | Implement resume-plan items 2–3 (restartable sweep, simulator reuse) | **G0**: container runs an ApexNav Habitat episode on GPU |
| W2 | Sep 21–27 | HabitatBot SDF + first converted world; teleop; camera parity render; ApexNav Habitat run on the 200-episode subset inside the container | Finish Table II sweep (3B), start 7B run | **G1**: ApexNav subset SR consistent with paper protocol; robot drives in a converted HM3D scene |
| W3 (G2 already passed on 14 Sep) | Sep 28–Oct 4 | `habitat_iface_bridge`, `discrete_executor`, `objectnav_evaluator`; first end-to-end ApexNav Gazebo episode; per-episode timing measured | Instrumentation (plan phase 3) | **G2**: one full Gazebo episode with metrics |
| W4 | Oct 5–11 | Freeze 200-episode subset; convert its ~20 scenes; slam_toolbox + drift model; parallel container launcher; C1 (sliding off) Habitat runs | 7B baseline on v0.2 | subset frozen |
| W5–6 | Oct 12–25 | ApexNav Gazebo sweep C2–C5 (2 repeats); all 36 scenes converted | — | **G3**: ApexNav transfer results |
| W7–8 | Oct 26–Nov 8 | `wmnav_ros2` node + polar executor; WMNav Gazebo C2, C3, C5; renderer A/B (E-B) full | WMNav Habitat C0/C1 with 7B | **G4**: WMNav transfer results |
| W9–10 | Nov 9–22 | Log-odds curiosity map (S2): implementation; Habitat noise-injection ablation (E-E); Gazebo C3/C5 runs | TAP gating threshold sweep (plan §6.1) | **G5**: S2 results |
| W11–12 | Nov 23–Dec 6 | C6 latency/async runs; heterogeneous roles 3B/7B (S5); VLFM wrapper if G3–G5 on time, else dropped and stated | Roles study (plan §6.2) | go/no-go VLFM |
| W13–14 | Dec 7–20 | SRCC, decomposition, statistics, figure drafts | MP3D / v0.1 runs if needed | **G6**: analysis complete |
| W15–16 | Dec 21–Jan 3 | Buffer, reruns | Buffer | — |
| W17–19 | Jan 4–24 | Full draft; extra ablations from internal review | — | draft v1 |
| W20–22 | Jan 25–Feb 14 | Internal review; code and data release (Docker image, converter, episode metadata, evaluator) | — | freeze 12 Feb |
| W23–24 | Feb 15–28 | Final buffer; submit by 26 Feb 2027 | — | submit |

---

## 9. Code layout (new directory `gazebo_track/`)

```
gazebo_track/
├── docker/               Dockerfile.apexnav-jazzy, compose.yaml, run.sh (flags of §2), entrypoint sourcing ROS + conda
├── third_party/ApexNav   clone of Robotics-STAR-Lab/ApexNav @ ros2-jazzy (GPL-3.0; our nodes stay separate packages)
├── hm3d2gz/              convert_scene.py, make_world.py, episode_meta.py, validate_scene.py, render_parity.py
├── habitatbot_description/  SDF/URDF, sensors, plugins; habitatbot_gz/ launch files
├── habitat_iface_bridge/    gz → /habitat/* contract, pose sources, drift model
├── discrete_executor/       Habitat discrete actions + polar primitive, handshake, step-equivalent counter
├── objectnav_evaluator/     episode runner, metrics, records, geodesic via habitat_sim PathFinder (host service)
├── wmnav_ros2/              WMNav agent wrapper (imports WMNavigation/src agent + maps, HTTP to host vLLM)
├── vlfm_ros2/               optional
├── analysis/                aggregation, SRCC, decomposition plots
└── worlds/, models/         generated (git-ignored; HM3D licence)
```

---

## 10. Risks and fallbacks

| Risk | Mitigation / fallback |
|---|---|
| Wheel-level dynamics (C4/C5) blocked by engine bugs | Run C4/C5 with the velocity-controlled body first (acceleration-limited commands); pursue featherstone joint fix or DART with decomposed collision in parallel; state the limitation if unresolved |
| Converter stalls (textures, scale, holes in scans) | Start with example scenes; Blender headless fallback; if still blocked by W4, run the study on the 5 best-converting scenes and say so |
| `ros2-jazzy` branch incomplete or buggy | Fallback container: Ubuntu 20.04 + ROS Noetic + Gazebo Classic 11 with the official `main` branch; the topic contract of §2 is unchanged |
| Rendering gap dominates the drop | E-B quantifies it at the VLM-output level; unlit vs lit variants; report it as a finding |
| Throughput | headless server-only Gazebo, `real_time_factor 0`, 3 containers, shared VLM servers; sweeps sequential per method |
| **Shared VLM servers across parallel slots** (found 15 Sep 2026: ApexNav's Flask servers are not thread-safe — GroundingDINO keeps per-call state on the module, SAM keeps the set image — so concurrent requests from two slots raced (HTTP 500 → client sleeps 20–30 s, up to 10× then exits); the client-side lock files, when shared between slots, starve one client for minutes) | servers run with `threaded=False` (server-side serialisation), each slot gets its own client lock dir (`APEXNAV_LOCKDIR`), perception sync timeout 15 s with per-episode stall counters; episodes with ≥3 stalled steps are quarantined and rerun; never (re)start containers while another slot is mid-episode (GPU/EGL + DDS discovery bursts stall perception for ~2 min) |
| Host instability (freezes, OOM on 2026-09-11) | container memory caps, cpuset pinning, no Firefox during sweeps, systemd scopes as in the resume plan |
| **Silent DDS image-stream stalls** (hit 2026-09-15: CycloneDDS best-effort ~1.2 MB image subscriptions died after ~1 h while small topics kept flowing; the bridge then republished a frozen RGB with live depth, invalidating 3 episodes before the planner finally lost odom) | bridge watchdog re-subscribes on stale rgb/depth and drops frames with rgb–depth stamp skew > 0.5 s; evaluator aborts the run (exit 3) when the planner never acts and records `rgb_frames`/`rgb_distinct` per episode; orchestrator restarts sim+perception and resumes; host `rmem_max` 2 GiB + `CYCLONEDDS_URI` 32 MB receive buffer; `aggregate.py`/`pair.py` exclude episodes whose RGB stream was not refreshing (< 0.3 distinct frames per step, or < 50 % distinct saved frames). Fallback if stalls recur: switch both containers to `rmw_fastrtps_cpp` (shared-memory transport) |
| WMNav reproduction still far from 72.2 | Use Qwen-7B as the common engine for Habitat and Gazebo; the transfer claim is within-engine, the Gemini reference anchors the absolute level |
| GPL-3.0 of ApexNav | Keep bridge/executor/evaluator as separate packages; modifications to ApexNav itself released under GPL |
| HM3D licence | Release converter + episode metadata + Docker recipe, never converted meshes |
| IROS 2027 date differs | Schedule has 4 buffer weeks; RA-L rolling is the fallback venue |

---

## 11. Immediate actions

User-only (need sudo, credentials, or a reboot):
1. Reboot to clear the NVIDIA 595.84/595.91 mismatch, then `sudo apt-mark hold 'nvidia-*595*' 'libnvidia-*595*'` (resume plan item 1).
2. `sudo usermod -aG docker ailab` and re-login.
3. Install NVIDIA Container Toolkit (`nvidia-container-toolkit` from NVIDIA's apt repo; `sudo nvidia-ctk runtime configure --runtime=docker && sudo systemctl restart docker`), then verify `docker run --rm --gpus all nvidia/cuda:12.4.1-base-ubuntu22.04 nvidia-smi`.
4. Provide the Matterport API token pair (already used for the val download) so `hm3d_val_glb_v0.2` (4 GB) can be fetched; optionally `hm3d_val_semantic_annots_v0.2` (2 GB).

Then (assistant, W1):
5. Create `gazebo_track/`, clone ApexNav `ros2-jazzy`, write the Dockerfile, build, run the ApexNav Habitat smoke episode inside the container (G0).
6. Download `hm3d_example_glb`, write `convert_scene.py`, produce the first Gazebo world, spawn a probe.
7. ~~Read ApexNav's Hydra config~~ Done 2026-09-14 (`gazebo_track/third_party/ApexNav`, commit 1ec9d15): `max_episode_steps: 500`, `success_distance: 0.2`, `forward_step_size: 0.25`, `turn_angle: 30`, `radius: 0.18`, depth `0.0–5.0 m`, discrete eval `allow_sliding: false`, velocity mode `allow_sliding: true`, LLM = Ollama `qwen3:8b` with pre-generated `llm/answers/`. Still to read: MPC velocity limits and the velocity-mode finish condition in `exploration_fsm.cpp`.
8. In parallel on the host: implement resume-plan items 2–3 so the Habitat baselines can finish.

## 11b. Status and next steps after week 1 (15 Sep 2026)

Done: full pipeline (HM3D→Gazebo, HabitatBot, bridge, evaluator, metrics parity), Habitat C0/C1 and Gazebo C2 on scene 00861 with three executor/infra iterations. Result (28 episodes, all valid): contact-mode executor SR 53.6 / SPL 29.8; progress-mode executor 92.9 / 45.6 and repeat 92.9 / 51.0 (24/28 outcome agreement); Habitat C0 85.7 / 44.4. Tables: `logs/gz/SUMMARY_00861.md`; chronology: `SETUP_NOTES.md`.

Week 2 status (15 Sep, midday): Habitat C0 on the frozen 200-episode subset done — SR 76.5 / SPL 39.4 / SoftSPL 42.4 (`logs/c0/c0_subset200.json`). Gazebo progress-mode repeats r1–r3 running on two slots (`week2_driver.sh`), collision ablation queued (`week2b_collision_ablation.sh`). Interim pairing on 31 common episodes: SR 71.0 (Habitat) vs 74.2 (Gazebo), agreement 84 %.

Next (week 2):
1. Generalise `gazebo_track/scripts/finish_scene_reruns.sh` (scene / run names / slots as arguments) and run progress-mode C2 with ≥3 repeats on the frozen 200-episode subset (`run_gz_subset.sh`), two slots, reference infra (single-threaded servers, per-slot locks, loopback DDS, no container starts mid-episode).
2. Habitat C0 on the same subset (`v2_subset200`) for the paired comparison; C1 optional.
3. C3 (slam_toolbox pose) on the subset once C2 repeats exist.
4. Collision-model ablation (decimated vs full mesh; r 0.18 vs 0.23) with ≥3 repeats on a 3-scene sub-subset.
5. E-B: extend to 20 scenes × 12 poses and add a brightness-matched Gazebo render (the ITM shift).
6. WMNav: resume smoke test (needs vLLM; only between Gazebo batches), then its ROS 2 node (W7).
7. Paper framing: add "executor semantics" as a decomposition factor (C2-contact vs C2-progress) — the largest single effect found so far.

## 12. Open items

- Python/ROS split (found 2026-09-14): habitat-sim has conda builds for Python 3.9 only; Jazzy's rclpy is Python 3.12. ApexNav's Python (habitat_evaluation.py, VLM servers, perception node) therefore runs on the host in conda env `apexnav` and reaches the container's ROS 2 graph through `rosbridge_server` using `gazebo_track/ros2shim` (an rclpy-compatible shim over roslibpy, shadowing rclpy / *_msgs / cv_bridge / message_filters so ApexNav's code runs unmodified). The container holds only the C++ planner, Gazebo, rosbridge and our rclpy nodes. Same planner binary serves Habitat C0/C1 and Gazebo C2–C5, which removes the port-fidelity confound.
- ApexNav velocity mode STOP: the ROS 2 planner publishes `/ros/state` (Int32, `ROS_STATE::FINISH`), `/ros/expl_result` and an Empty on `/traj_server/stop` when it finishes (`exploration_fsm.cpp`). The evaluator subscribes to these in velocity mode; in discrete mode it uses the `stop` action index on `/habitat/plan_action`. Remaining: read the finish condition itself (distance/confidence rule) and the MPC velocity limits.
- Exact IROS 2027 deadline and page limit.
- Whether MP3D (21 categories) is in scope for Paper 1; default: HM3D v0.2 only for the Gazebo track, MP3D stays Habitat-only.
