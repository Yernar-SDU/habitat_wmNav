# Sweep B: DRL ObjectNav + VLM-RL hybrids + Gazebo RL (agent report, verified refs; some 2026 IDs flagged for recheck)

Part 1 DRL baselines:
- DD-PPO 1911.00357: 2.5B steps, 64 V100, 2.75d; no-GPS+compass 0.15 SPL.
- Red Rabbit 2104.04112 (ICCV21): 24.5 SR/8.1 SPL MP3D; brittle RNN under segmentation shift.
- Stubborn 2203.07359: heuristic beats RL (23.7 SR); false detections compound.
- PONI 2201.10029: "up to 1600x lower training cost than RL".
- OVRL 2204.13226; OVRL-v2 2303.07798: 64.0 SR/29.0 SPL HM3D test-std, positive scaling.
- PIRLNav 2301.07302: BC 77k demos (500M steps, 64 GPUs) + RL FT (300M, 16 GPUs): 65.0/33.0 HM3D; naive RL-FT causes catastrophic destructive updates.
- ZSON 2206.12403: 31.3 SR Gibson zero-shot via CLIP goals.
- Habitat-Web 2204.03514: 70k demos (35.4 SR) beat RL on 240k trajectories; RL needs "tedious reward engineering" for human-like search.
- ProcTHOR 2206.06994: scene diversity bottleneck. EmbCLIP 2111.09888: unseen categories 17->8 SR.
- Skill-Fusion (Robotics 2023, 10.3390/robotics12040104): 64 SR/0.36 SPL HM3D val w/ GT seg (55/0.32 real seg); real Husky: pure RL failed 2/3 trials, ignored narrow passage because exploration reward ∝ explored area (REWARD MISSPEC CASE).

Part 2 RL-FT of VLM/VLA:
- VLN-R1 2506.17221: Qwen2-VL 2B/7B, SFT 1.83M + GRPO time-decayed reward; 8xA800; R2R val-unseen 30.2/21.8. Sim only.
- Nav-R1 2509.10884: 110K CoT, GRPO 3 rewards, LoRA r6; Fast-in-Slow n≈3; R2R-CE 72.5/68.8; HM3D-OVON 42.2/20.1; real WHEELTEC R550 + Jetson Orin Nano w/ CLOUD offload (~95ms WiFi 6E).
- OctoNav-R1 2506.09839: Nav-GRPO + online RL stage (rare). Details not extracted.
- NavDP 2505.08712 (IL+critic, not RL); X-NavDP 2607.28560: RL post-training GQRM, sim SR 61.2->84.3, real hard 10->65.
- NaVILA 2412.04453 (RSS25): VLM mid-level language actions low-freq + Isaac Lab RL locomotion; Go2/H1/T1 zero retraining; vision-cond locomotion +14-21% SR; real 88/75 SR.
- SayNav 2309.04077: LLM scene graph subgoals -> pretrained RL PointNav; 95.35 SR multi-object.
- PixNav 2309.10309: LLM planner + IL pixel-goal follower.
- NOT RL: Uni-NaVid 2412.06224 (token merge 5Hz), MobilityVLA 2407.07775 (Gemini 1.5 Pro 10-30s per call vs 0.19s controller; naive direct waypoint 0% SR), ReLEP 2409.15658, GOAT 2311.06430 (83% SR 675 real goals, modular), RoboVLMs 2412.14058 (manip).
- VLM as reward: Sensei 2503.01584 (ICML25), FuRL 2406.00645, Large Reward Models 2603.16065, VLM-AR3L 2607.00483. WMNav is NOT RL.
- World models: NWM 2412.03572 not RL (planning by imagination). DreamerNav (PMC12510832), AirDreamer 2606.03252 (Isaac Sim, point-goal, 59.3 vs 54.0). Never semantic ObjectNav.
- Other RL-VLN: ActiveVLN 2509.12618 (+9.7 SR RxR), SRGPO 2512.02631, VAGEN 2510.16907 (WorldModeling reward).

Part 3 Gazebo RL:
- gym-gazebo 1608.05742, gym-gazebo2 1903.06278 (MARA arm). DRL-robot-navigation (Cimurs RA-L 2022): TD3 mapless point-goal polar coords, Velodyne, Gazebo classic+Noetic. turtlebot3_drlnav ROS2 Foxy port TD3/SAC LiDAR point-goal.
- Throughput: Isaac Lab ~1.1M FPS 4096 cartpole; ~90K FPS ANYmal; Gazebo classic CPU-bound ~1K steps/s ("not suitable for large-scale RL").
- Gazebo+LLM/VLM systems: NaturalNav (Harmonic, TB4, GroundingDINO+LLM -> Nav2), nav2-vlm (GPT-4V waypoints -> Nav2, TB3), Co-NavGPT2 (VLM frontier assignment, Habitat + real Go2 ROS2), osmAG-LLM, SysNav (classical A*/move_base). NONE replace local planner with RL; none Gazebo RL uses semantic goals.

Synthesis open problems:
(a) latency mismatch: MobilityVLA 10-30s; DualVLN 2512.08186 (2Hz sys2 / 30Hz diffusion); TIC-VLA 2602.02459 (0.5Hz VLM -> 10Hz policy, RL under simulated latency real SR 0.70->0.85); SPARK-VLN 2607.16806, AsyncVLA 2602.13476 (stream partial hidden states 0.8->0.2s). [flag: recheck 2026 IDs]
(b) RL local policy consuming VLM value/curiosity maps as observation: NO CLEAN INSTANCE FOUND. Genuine gap.
(c) RL for stop decision / when-to-query budgeting: none found; fixed schedules everywhere.
(d) VLM reward failure: "Dark Side of Rich Rewards" 2409.15922 (false-positive cosine rewards; BiMI fix), RoboRMBench 2609.05401 (reward models flip on paraphrase), Skill-Fusion narrow passage.
(e) sim2real: locomotion RL transfers robustly (NaVILA), semantic grounding harder (NavDP needed GS real-to-sim +30%).
(f) Gazebo never used for semantic ObjectNav RL.
