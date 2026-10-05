# Synthesis draft: problem scopes for VLM + DRL ObjectNav in Gazebo

## Verdict
Yes — there is a defensible paper at this intersection, but NOT "VLM + DRL for ObjectNav in Gazebo" as a generic method. The literature has consolidated: semantic reasoning = VLM/LLM (zero-shot or GRPO-tuned), local control = Nav2/classical or Isaac-Lab RL locomotion, evaluation = Habitat (kinematic). The verified empty cells are:
 E1. No physics-based (Gazebo/ROS 2) evaluation of any VLM world-model/value-map ObjectNav agent; every SR/SPL number in the field is kinematic Habitat (sweep A gap 8, sweep E gap 3). WMNav specifically has zero ROS/real code (sweep A).
 E2. No study of value-map memory (WMNav CVM min-fusion, VLFM mean, GAMap max) under odometry/SLAM drift; all assume GPS+compass (sweep D problem 2; VLMaps admits drift sensitivity).
 E3. No same-codebase comparison of fusion rules (min vs max vs log-odds) under controlled VLM-score noise (sweep D problem 1; AECNav log-odds +10% SR but unreleased, not controlled).
 E4. No RL policy that consumes a VLM value/curiosity map or VLM subgoal as observation; no RL for query budgeting / stop decision under latency (sweep B gaps b, c).
 E5. No ObjectNav benchmark with dynamic humans in Gazebo+ROS 2; Arena 4.0 + HuNavSim have humans but geometric goals; ZONDA (2607.21025) just did dynamic ObjectNav in Habitat only (sweep E §4).
 E6. No latency/cost-aware evaluation outside Habitat (RTNav 2608.26496 SCT metric is Habitat-only; Sensors 2026 Gazebo LLM latency benchmark is point-goal). WMNav/VLMnav report no latency/cost at all.
 E7. No ObjectNav sim-to-real predictivity (SRCC) study since Gervet 2023; nobody tested whether a physics sim closes the 0.2–0.7 SRCC gap (sweep E).
 E8. Sliding: Kadian 2020 found wall-sliding was THE sim2real culprit; VLMnav admits disabling sliding = "drastic decrease"; WMNav inherits VLMnav's motion model → citable, unmeasured risk.

## Candidate scopes (ranked)
S1. Habitat→Gazebo sim-to-sim transfer study of VLM world-model ObjectNav (anchor: WMNav; baselines VLFM, ApexNav ROS2 branch). Matched HM3D scenes (glb→SDF) and matched episodes; TurtleBot3-class diff-drive; slam_toolbox pose; no sliding; real-time VLM latency. Decompose the drop: rendering (same pose, both renderers, compare PredictVLM scores) / pose drift / dynamics+collision / latency. Report SRCC across methods. Fills E1, E2, E6, E7, E8. Feasibility HIGH (stack installed). Novelty HIGH (first). Risk: engineering of world conversion; Gazebo Classic EOL.
S2. Pose-robust probabilistic curiosity map: replace min-fusion with log-odds (+decay, +VLM confidence via prompt-ensemble variance or self-consistency), controlled ablation min/max/mean/log-odds under injected VLM noise (Habitat) and real drift (Gazebo). Extends plan §6.1 (TAP gating) to whole memory. Fills E2, E3. Feasibility HIGH. Novelty MED-HIGH.
S3. RL "when to think" gate: small discrete-action policy (PPO/DQN) deciding continue / re-query VLM / enter goal-approach / stop, observation = CVM stats + detector confidence + time since query + LiDAR; reward = success − time − collisions − λ·VLM calls − false stop. Train in Habitat with a measured latency model (fast), evaluate in Gazebo real-time. Fills E4, E6. Feasibility MED (VLM-in-loop training cost; mitigate with cached VLM outputs / surrogate). Novelty HIGH (no instance found). This is the honest DRL contribution.
S4. Gazebo+ROS 2 dynamic-human ObjectNav benchmark (HuNavSim / Arena 4.0 actors + semantic category goals + SCT metric). Fills E5, E6. Feasibility MED-HIGH. Novelty HIGH but "benchmark paper" bar: needs ≥3 baselines and release. Natural container for S1–S3.
S5. Heterogeneous VLM roles under real-time stepping (plan §6.2 extended): in Gazebo the robot moves while the VLM thinks, so role latency has a physical cost → Pareto SR vs SCT vs $/episode. Fills E6. Feasibility HIGH. Novelty MED (extends own plan).
S6. VLM-guided RL local controller replacing Nav2 (classic "VLM+DRL"): LOW novelty — Gazebo RL is point-goal TD3 (Cimurs), Skill-Fusion showed pure RL fails on real Husky, all Gazebo+LLM systems use Nav2. Only worth it if RL is latency-aware (TIC-VLA-style) — fold into S3 instead.
S7. Distill Gemini WMNav rollouts into Qwen2.5-VL-3B (CompassNav recipe, EasyR1 LoRA-GRPO 1×24GB claim). Feasible-with-care; not Gazebo-specific; good Paper-2 filler.

## Recommended paper 1 (RA-L / IROS 2027)
Title idea: "Does It Survive Physics? A Habitat-to-Gazebo Study of VLM World-Model Object Navigation, with a Pose-Robust Curiosity Map"
Claims: (C1) first physics/ROS 2 evaluation of VLM world-model ObjectNav with matched episodes; SRCC vs Habitat. (C2) failure decomposition: rendering vs pose vs dynamics vs latency. (C3) log-odds curiosity map + gated TAP recovers X of the drop and improves Habitat SPL (plan §6.1 target ≥34.9 SPL at 72.2 SR).
Experiments: E-A Habitat reproduction (done/in progress). E-B Renderer A/B on identical poses (cheap, 1 day compute). E-C Gazebo runs: 200-episode subset × {WMNav, WMNav+logodds, VLFM, ApexNav, Nav2-frontier baseline} × 3 seeds; pose = {GT, slam_toolbox, GT+synthetic drift}; sliding = off. E-D latency: sync vs async stepping, 3B vs 7B vs Gemini, report SCT.
Figures: gap matrix; SRCC scatter Habitat vs Gazebo; drop decomposition bars; CVM under drift (min vs log-odds) heatmaps; SR–SPL–SCT Pareto.
Compute: Gazebo ≈ real time; ~5 min/episode → 200 eps ≈ 17 h per config; 15 configs ≈ 10 days wall-clock on one machine; parallelizable 2–3 Gazebo instances on 24 cores; VLM 3B via vLLM ~8 GB.

## Paper 2 (later, CoRL/ICRA 2028): "Learning When to Think" RL gate + dynamic humans benchmark (S3+S4), optionally distillation (S7).

## Machine readiness (verified locally)
ROS 2 Humble; Gazebo Classic 11.10.2 (no gz-sim); gazebo_ros_pkgs; Nav2 + nav2_bringup; slam_toolbox; cartographer; TurtleBot3 (gazebo, navigation2, cartographer); realsense2_camera; Isaac Lab envs (isaaclab-5, isaaclab_go2, go2_rl w/ rsl-rl); conda wmnav + vllm-server; RTX 4090 (NVML mismatch right now: kernel 595.84 vs userspace 595.91.07 → reboot needed before GPU runs).

## Risks / reviewer objections
- "Gazebo is not photorealistic; VLM drop is just rendering" → E-B isolates it; also test with HM3D textures (glb carries textures).
- "Why not Isaac Sim?" → ROS 2 maturity, CPU physics fine for one robot, HuNavSim, community; Isaac Lab used for RL training only (NaVILA pattern). State it.
- Gazebo Classic EOL Jan 2025 → decide Classic (installed, gazebo_ros_pkgs on Humble) vs Fortress/Harmonic (ros_gz). [fill from Gazebo sweep]
- HM3D license: release conversion scripts + episode files, not meshes.
- 40-macro-step budget → convert to distance/time budget; report primitive-equivalent.
- Statistical power: 200 eps → ±6.9 pts (95% CI) per config; paired comparisons on same episodes reduce variance; 3 seeds.
- Gemini stochasticity/cost → local Qwen 7B as the main engine; Gemini for one reference run.
