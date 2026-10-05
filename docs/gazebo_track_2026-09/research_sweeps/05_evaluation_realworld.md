# Sweep E: evaluation methodology, latency/cost, real-world, dynamic, reproducibility (agent report, verified refs)

Metrics/protocol:
- SPL Anderson 1807.06757; SoftSPL Datta 2009.03231 (rank disagreement SPL vs SoftSPL); DTG/DTS on Habitat leaderboards.
- ObjectNav Revisited Batra 2006.13171: STOP + 1.0m + oracle-visibility. "Semantic Visual Navigation by Watching YouTube" (NeurIPS20): same policies oracle-stop 0.53 SPL/0.79 SR vs policy-stop 0.22/0.39.
- WMNav own threshold (0.1m to viewpoint / 1.0m); VLMnav 1.2m ("1.0-1.5 ambiguous"). Not apples to apples.
- Step budgets: 500 primitive vs 40 macro (WMNav/VLMnav MAX_STEPS 40, 0.5-1.7m/step). Never reconciled.
- HM3D v0.1 (120 scenes, 2000 val eps, 6 cats) vs v0.2 (216 scenes, 1000 val eps, no floor traversal, annotation fixes) — habitat-lab issue #2146 (Jan 2025): same model scores worse on v2, stop-distance discrepancy. MP3D 21 cats vs HM3D 6.
- "Is it worth it?" / "Where are we..." NOT FOUND. Retrospectives on Embodied AI Workshop 2210.06849. Habitat 2023 moved to continuous actions + v0.2 "for easier sim-to-real".

Latency/cost:
- WMNav/VLMnav/InstructNav/ESC/L3MVN/OpenFMNav/NavGPT: no latency/cost numbers. VLMnav GitHub open issue asking for $ estimate. VLFM: "consumer laptop" claim.
- Das, Hussain, Nawaz, Sensors 2026 26(2):608 doi:10.3390/s26020608: Gazebo Fortress + ROS2 Nav2 + TurtleBot4, LLMs GPT-3.5/4o/5, Claude 3.7, Gemini 2.5 Pro, Mistral-7B, DeepSeek, LLaMA-3.3-70B, Qwen-2.5-72B; 900+ trials; latency ~1.1s (GPT-4o) to ~10s (Gemini 2.5 Pro) to ~12s (GPT-5); NL command -> Nav2 goal parsing 94-100%. NOT semantic ObjectNav, no pedestrians.
- RTNav 2608.26496 (Aug 2026): SOTA zero-shot ObjectNav degrades when wall-clock counts; "Success weighted by Completion Time"; +11% SR. Habitat only.
- AECNav real 95% / 40 trials ~5Hz. Uni-NaVid 5Hz, remote A100 (~0.2s for 4 actions). Nav-R1 ~95ms server, Jetson Orin Nano + cloud (on-device "prohibitively slow"). EfficientNav NeurIPS25 Jetson AGX Orin 6.7x. VL-Nav 2502.00931 30Hz Orin NX.
- Typical: 1-12 s per API decision; sub-second only for trained/distilled on-device.

Real-world:
- Gervet Sci. Robotics 2023 (2212.00922): end-to-end RL 77% sim -> 23% real; modular 81 -> 90; classical 80 real; SRCC 0.20 -> 0.60-0.70 after fixing depth noise/navmesh.
- VLFM Spot: no trial count/SR. GOAT 2311.06430: Spot, 9 homes, 675 goals, 83% SR (94 cat/86 img/68 lang), 60%->90% with lifelong memory; pilot people-as-dynamic-obstacles. GOAT-Bench 2404.06609 sim.
- HomeRobot OVMM 2306.11565 / 2407.06939: Stretch, real 20 eps 20% RL / 15% heuristic; UniTeam real 33.3% vs 50% inconsistent in own tables; perception main bottleneck.
- OK-Robot 2401.12202: 10 homes, 171 trials, 58.5% (82.4 decluttered).
- NaVILA real 88% / 75% complex; GPT-4o baseline 53%. SEEK 2405.09822 legged urban. 
- Failure causes: OV misclassification, image domain gap, memory retrieval, latency forcing cloud. Dynamic humans NOT isolated as failure category anywhere.

Dynamic:
- Habitat 3.0 2310.13724 SocialNav ≠ ObjectNav; no semantic goals + humans combo.
- Arena-Rosnav/Arena-Bench 2206.05728 (ROS1, Gazebo/Flatland/Unity, pedsim, point goals). Arena 4.0 2409.12471 (ICRA25): ROS2 + Nav2 + Gazebo/Unity + HuNavSim + LLM world gen; still geometric goals; SocialNav2025 competition host.
- HuNavSim 2305.01303: first ROS2 human nav sim, Gazebo Classic/Fortress, 6 behaviors, PoseStamped goals.
- pedsim_ros, SocNavBench (10.1145/3476413), SEAN 2.0 2009.04300 (Unity, ROS1), CrowdNav 1809.08835 (no ROS).
- VERIFIED GAP: no Gazebo+ROS2 dynamic-human + semantic ObjectNav benchmark. Arena 4.0 closest infra.

Reproducibility:
- Closed-only: VLMnav, InstructNav, NavGPT, CogNav best. Open: VLFM, NaVid, Uni-NaVid, NaVILA. WMNav both (Table III numbers). CogNav: LLaMA3.1-8B+CogVLM2-19B 62.6/17.2 vs GPT-3+GPT-4v 72.5/26.2. CompassNav closes gap. NavBench 2506.01031, DivScene 2410.02730 (NatVLM fine-tuned > GPT-4o +20% SR).

Gaps: (1) no latency/cost-aware metric outside Habitat; (2) step budget incomparability; (3) near-absence of physics-based sim results (only NaVILA VLN-CE-Isaac, Habitat 3.0); (4) no dynamic-human ObjectNav in ROS2/Gazebo; (5) open ≤8B vs proprietary leaderboard under one protocol missing; (6) seeds/CIs rarely reported (only 2608.09816 Hierarchical Fast-Slow ReAct ±1.7/5.05; GOAT SE). "What Matters in RL-Based ObjectNav" ECCV26 Wang (rpg.ifi.uzh.ch): human 98% vs best RL 85.3%.
Sim2real predictivity: Kadian 1912.06321 SRCC PointNav 0.18 -> 0.844 after sliding off; Gervet ObjectNav SRCC 0.20 -> 0.6-0.7; Silwal 2310.02219 SRCC 0.929 (ImageNav). NO ObjectNav SRCC follow-up 2024-2026; nobody has tested whether a physics sim (Gazebo) closes remaining SRCC gap — exact question a Gazebo benchmark answers.
