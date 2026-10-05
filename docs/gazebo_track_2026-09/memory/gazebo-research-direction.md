---
name: gazebo-research-direction
description: Research direction and 2026-09-14 decisions for the Gazebo track — Paper 1 is a Habitat→Gazebo transfer study anchored on ApexNav (ros2-jazzy, Docker Harmonic) then WMNav with a log-odds curiosity map; RL query gate is Paper 2
metadata: 
  node_type: memory
  type: project
  originSessionId: ec8765fb-e4b4-422c-8de1-e1335190e986
  modified: 2026-09-11T15:47:49.965Z
---

On 2026-09-11 the user asked for deep research into problem scopes for "ObjectNav via VLM and DRL on Gazebo". Six literature sweeps (results in the repo file `RESEARCH_SCOPES_GAZEBO.md` and the artifact "ObjectNav Beyond Habitat") produced this direction:

- Paper 1 (RA-L / IROS 2027): Habitat→Gazebo sim-to-sim transfer of WMNav-class agents on matched HM3D scenes and episodes, decomposing the drop into rendering / pose / dynamics / latency, plus a pose-robust log-odds curiosity map replacing WMNav's min-fusion (extends the existing plan §6.1 TAP gating and §6.2 heterogeneous roles).
- Paper 2: RL "when to think" gate (continue / re-query VLM / approach / stop) trained in Habitat under a measured latency model, evaluated in Gazebo with HuNavSim pedestrians; optional Gemini→Qwen-3B distillation.
- Rejected as headline: a VLM-guided DRL local controller replacing Nav2 (low novelty; Gazebo RL is point-goal only).

**Why:** every published ObjectNav number is kinematic Habitat; no VLM world-model agent has been run under physics/SLAM/latency; no RL policy consumes a VLM belief map or learns query timing; no Gazebo/ROS 2 ObjectNav benchmark with dynamic humans exists.

**How to apply:** when the user works on Gazebo/ROS 2 integration, frame it as the measurement paper above, not as a new navigation method. Machine facts (verified 2026-09-11): ROS 2 Humble, Gazebo Classic 11 (no gz-sim), Nav2, slam_toolbox, TurtleBot3 sim, Isaac Lab + Go2 RL envs; plan is prototype on Classic, then move to Harmonic via ros_gz. Related: [[wmnav-machine-constraints]], [[table2-sweep-resume-state]].

**Decisions 2026-09-14 (user):** platform = Ubuntu 24.04 + ROS 2 Jazzy + Gazebo Harmonic in Docker (host keeps Habitat/WMNav/vLLM); anchor method = ApexNav `ros2-jazzy` branch first, WMNav second, VLFM optional; robot = generic diff-drive "HabitatBot" (r 0.18 m, camera 0.88 m, 640×480, 79° HFoV, tilt joint); models = local only (Gemini only for the one reference run); deadline = IROS 2027 (~1 Mar 2027). Detailed plan, topic contract, conditions C0–C6 and 24-week timeline live in the repo file `GAZEBO_TRACK_PLAN.md`. Key fact: ApexNav's Habitat eval already runs through ROS topics `/habitat/camera_rgb|camera_depth|odom|sensor_pose`, `/detector/label`, `/habitat/plan_action`, and has a `/cmd_vel` velocity mode, so the Gazebo port is an adapter. HM3D on disk is `.basis.glb` (Basis textures, not convertible); need `hm3d_val_glb_v0.2` download with the Matterport token.

Archive of the research sweeps, page sources, transcripts and these memory notes: repo `docs/gazebo_track_2026-09/` (README there lists artifact URLs). Host setup for the Gazebo track (apt holds, docker group, NVIDIA Container Toolkit 1.20, cpu-perf-cap unit) was completed 2026-09-14; scripts in `gazebo_track/scripts/`.
