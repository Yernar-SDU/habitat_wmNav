# Sweep D: World models, value maps, memory (agent report, verified refs)

Key facts to carry into synthesis:
- WMNav 2503.02247: CVM min-fusion (Eq.3), irreversible, no uncertainty channel; no robustness test to a wrong VLM call.
- VLFM 2312.03275: confidence-weighted running mean (reversible), confidence geometric not model-derived; real-time on Spot w/ one 4090 Max-Q 16GB; false positives admitted.
- GAMap 2410.23978: max-fusion (monotone increasing) -> false-positive lock-in, mirror of WMNav.
- ApexNav 2504.14478: confidence-weighted target-centric fusion, ablated vs max; limits: assumes target visible, weak-context targets.
- AECNav 2608.10817 (Aug 2026): per-cluster log-odds belief (+sem, +miss), clamped; ablation +10% SR from log-odds alone; 84.7 SR HM3D-v2, 57.3 HM3D-OVON, 51.3 MP3D; 95% over 40 real quadruped trials at ~5Hz. Code unreleased (per plan). Not a same-codebase ablation vs min/max.
- OpenBelief-Nav 2608.13923: belief-weighted retrieval UNDERPERFORMS consensus (60/78 vs 58/78?) -> Bayesian not automatically better.
- SysNav 2603.06914 (Mar 2026): VLM restricted to room-level; 190 real trials, wheeled/quadruped/humanoid.
- TriHelper 2403.15223: heuristic patches; -3.05% false-positive commitment.
- Mem2Ego 2502.14254, MemoNav 2402.19161 (learned reversible forgetting), MTU3D 2507.04047 (learned fusion, 1M traj), SayNav 2309.04077, OpenIN 2501.04279 (moved objects, CRSG), Uni-NaVid 2412.06224 (5Hz token memory), Nav-R1 2509.10884 (GRPO, fast-in-slow).
- NWM 2412.03572 (1B CDiT, CEM/LPIPS, short horizon, not ObjectNav), GenEx 2412.09624, CompACT 2603.05438 (40x latency), 2608.09073 monotone cost, 2608.26190 latent compatibility, OccPlanner 2608.14160 (occupancy prediction, NavDP 20->85% SR cluttered), DreamerNav / DreamerV3 TurtleBot3 LiDAR 2512.03429 (local nav only).
- No generative world model reports HM3D/MP3D ObjectNav SR/SPL. Two literatures disjoint.
- Scene graphs: ConceptGraphs 2309.16650 (external SLAM), HOV-SG 2403.17846 (not real-time, static only, 55% real multi-floor), SG-Nav 2410.08189 (credibility re-perception), Clio 2404.13696 (real-time onboard), OK-Robot 2401.12202 (58.5% real; largest failure semantic retrieval 9.3%), VLMaps 2210.05714 ("sensitive to odometry drift" stated).
- No value-map/scene-graph paper injects controlled odometry noise. Partsey CVPR'22 shows GPS+compass removal collapses PointNav.
- Uncertainty: KnowNo 2307.01928; "Uncertainty-Informed Active Perception for OV ObjectNav" 2506.13367 (MC prompt ensembling -> mean+var sensor model, bandit frontier); OO-POMDP MOS (Wandzel ICRA'19), 3D-MOS, GenMOS 2303.03178, OVAMOS 2503.02106 (VLM value map + Bayesian decay + POUCT; 120 sim HM3D multi-object + real office), Inter-POMDP 2607.10437.
- Open problems: (1) fusion rules ad hoc/irreversible, no controlled same-codebase comparison; (2) privileged pose everywhere; (3) per-episode memory; (4) dynamic objects; (5) learned WMs absent from ObjectNav; (6) stopping belief heuristic.
- Cost: 2D value maps ~free; Clio borderline; generative WMs expensive.
