# Research scopes: VLM + DRL object navigation evaluated in Gazebo

Companion to `wmnav_plan.md`. Written 2026-09-11 from six literature sweeps (~120 primary sources, 2019 to Aug 2026)
plus a check of what is installed on this workstation. The full report with the gap map, evidence, ranked scopes,
experiment plan and reference list is published as the artifact "ObjectNav Beyond Habitat" (link in the session
that produced this file). This file is the short version.

## Verdict

Yes, there is a paper here, but not "VLM + DRL for ObjectNav in Gazebo" as a generic method. The field has settled on
VLM/LLM for semantic reasoning, Nav2 or Isaac-Lab RL for control, and Habitat for evaluation. The empty cells are:

1. Every published ObjectNav SR/SPL is from Habitat's kinematic agent; no VLM world-model agent (WMNav, VLFM, ApexNav,
   SysNav, AECNav) has run under physics, SLAM pose or real latency. WMNav has zero ROS/real-robot code.
2. Value-map memories (WMNav min-fusion, GAMap max, VLFM mean) assume perfect pose; nobody injects odometry drift.
3. Fusion rules (min/max/mean/log-odds) have never been compared in one codebase under noisy VLM scores
   (AECNav 2608.10817 does log-odds, +10 SR, code unreleased).
4. No RL policy consumes a VLM value/curiosity map or learns when to query the VLM / when to stop. Hybrids use fixed
   schedules (Nav-R1, DualVLN, TIC-VLA).
5. No Gazebo/ROS 2 ObjectNav benchmark with dynamic humans (Arena 4.0 + HuNavSim have humans, geometric goals only;
   ZONDA 2607.21025 did dynamic ObjectNav in Habitat).
6. Latency/cost unreported by WMNav/VLMnav/SG-Nav/UniGoal; RTNav 2608.26496 shows SOTA degrades when wall-clock
   counts (Habitat only).
7. No ObjectNav sim-to-real predictivity study since Gervet 2023 (SRCC 0.2 to 0.7); nobody asked whether a physics sim
   in between recovers correlation.
8. WMNav inherits VLMnav's wall-sliding motion model; VLMnav admits disabling sliding causes a "drastic decrease";
   sliding was THE culprit in Kadian 2020 (SRCC 0.18 to 0.84) and 2507.01667 reconfirms.

## Ranked scopes

| # | Scope | Fills | Verdict |
|---|---|---|---|
| S1 | Habitat-to-Gazebo sim-to-sim transfer study of WMNav-class agents on matched HM3D scenes/episodes; decompose drop into rendering / pose / dynamics / latency; SRCC across WMNav, VLFM, ApexNav | 1, 2, 6, 7, 8 | Core of Paper 1 |
| S2 | Pose-robust log-odds curiosity map (+VLM confidence via prompt-ensemble variance, decay, missing-detection evidence) with gated TAP; same-codebase ablation min/max/mean/log-odds under injected noise (Habitat) and drift (Gazebo) | 2, 3 | The fix inside Paper 1; extends plan §6.1 |
| S3 | RL "when to think" gate: 1–2 Hz discrete policy {continue, re-query, approach, stop} over CVM stats + detector confidence + time since query + LiDAR; trained in Habitat under a measured latency model with cached VLM outputs, evaluated in Gazebo | 4, 6 | The DRL contribution, Paper 2 |
| S4 | Gazebo/ROS 2 ObjectNav benchmark with HuNavSim pedestrians, SCT metric, 3+ baselines, release scripts not meshes | 5, 6, 1 | Container for Paper 2 |
| S5 | Heterogeneous VLM roles under real-time stepping (SR vs completion time vs $/episode Pareto) | 6 | Fold into Paper 1; extends plan §6.2 |
| S6 | VLM-guided DRL local controller replacing Nav2 | 4 (weakly) | Skip as headline: Gazebo RL is point-goal only, all Gazebo+LLM systems keep Nav2, Skill-Fusion showed pure RL failing on a real Husky |
| S7 | Distil Gemini WMNav rollouts into Qwen2.5-VL-3B (CompassNav recipe; EasyR1 claims 3B LoRA-GRPO fits 1x24 GB) | open-weight gap | Optional Paper 2 add-on |

**Paper 2 plan (27 Sep 2026): `~/Desktop/habitat_wmNAV/paper2_when_to_think/PLAN.md`** — S3 + S4 (+ optional S7) written up as
"Learning When to Think", with the experiment matrix, timeline and open decisions. Motivated by Paper 1's cadence result
(one observation per action recovered 9 of the 12.5 points).

## Paper 1 in one paragraph

Working title: "Does It Survive Physics? A Habitat-to-Gazebo Study of VLM World-Model Object Navigation, with a
Pose-Robust Curiosity Map." RA-L with IROS 2027 option. Claims: (C1) first physics-grounded evaluation of VLM
ObjectNav on matched episodes, with Habitat-to-Gazebo correlation per method; (C2) decomposition of the drop into
rendering (same poses, both renderers, same VLM), pose (GT / slam_toolbox / GT+drift), dynamics (sliding off,
physics collisions) and latency (sync vs async stepping); (C3) log-odds curiosity map + gated TAP is the most
drift-robust memory and reaches 72.2 SR at >= 34.9 SPL on HM3D v0.2. Experiments: E-A Habitat reproduction (existing
plan); E-B renderer A/B (~1 GPU-day); E-C Gazebo sweep, 200-episode HM3D v0.2 subset x {WMNav, WMNav log-odds, VLFM,
ApexNav, Nav2 frontier} x 3 pose sources (~5–7 wall-clock days on 3 parallel Gazebo instances); E-D latency/roles;
E-E fusion ablation under injected noise in Habitat. Statistics: paired McNemar on identical episodes, 3 seeds, CIs,
primitive-step equivalents reported next to the 40-decision budget.

## Machine (verified 2026-09-11)

ROS 2 Humble; Gazebo Classic 11.10.2 (EOL Jan 2025; gz-sim not installed); gazebo_ros_pkgs; navigation2 +
nav2_bringup; slam_toolbox; cartographer; turtlebot3 gazebo/navigation2/cartographer; realsense2_camera; conda envs
wmnav, vllm-server, isaaclab-5, isaaclab_go2, go2_rl (rsl-rl). NVIDIA driver mismatch: kernel 595.84 loaded vs
userspace 595.91.07, nvidia-smi fails until reboot.

Gazebo decision: prototype converter + WMNav ROS 2 node on Classic 11 now; move worlds to Gazebo Harmonic via ros_gz
before the transfer sweep so the 2027 benchmark is on a supported release (verify the Humble + Harmonic ros_gz
packages first).

## Engineering facts for the scene pipeline

- No Habitat-scan-to-Gazebo converter exists (ROS-X-Habitat 2109.07703 called MP3D import "not practical", 2022).
- Use HM3D OBJ+MTL+JPG export, not GLB (habitat-sim #662: Basis textures lose UVs on import).
- SDFormat 1.11 `optimization="convex_decomposition"` times out at 300 s on big meshes (sdformat #1384): split per room.
- Gazebo PBR/lightmap indoor rendering is under-lit (gz-rendering #885): add lights; treat rendering as a measured factor.
- Gazebo depth camera ignores the SDF <noise> tag: use gazebo_noisy_depth_camera or add noise in the node.
- Semantic labels (.semantic.glb + TSV) and navmesh do not travel with geometry: carry them over for spawn/goal GT.
- Release scripts + episode files, not converted meshes (HM3D licence).

## Timeline (Gazebo track, parallel to wmnav_plan.md phases)

- Weeks 1–3: scene pipeline for 3 scenes; TurtleBot3 + RGB-D (pitch -14°, 79° HFoV) + slam_toolbox + Nav2 in one HM3D
  scene; evaluator node (STOP within 1.0 m + oracle visibility, GT pose from Gazebo).
- Weeks 3–5: WMNav ROS 2 node (panorama by rotation, PolarAction -> Nav2 NavigateToPose, geometric stop); episode
  runner; renderer A/B.
- Weeks 5–9: transfer sweep, latency sweep; log-odds map ablated in Habitat then Gazebo.
- Weeks 9–12: SRCC analysis, decomposition, figures, writing; ApexNav ROS 2 branch + VLFM wrapper as baselines.
