# Native habitat-lab evaluation vs Habitat ROS server (H-ROS), 200-episode subset

SR / SPL: the agent's own rule (habitat-lab ObjectNav, STOP within 0.1 m). SR@0.1, SR@0.2, SPL@0.2: recomputed from the geodesic distance at the stop (STOP called and distance < threshold). H-ROS success is at 0.2 m. Percent; mean ± sd over repeats.


## VLFM

| run | n | SR (native) | SPL (native) | SR@0.1 | SR@0.2 | SPL@0.2 | steps | collisions |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| vlfm_r1 | 200 | 43.0 | 19.2 | 43.0 | 64.5 | 30.7 | 185 | 8.0 |
| vlfm_r2 | 200 | 43.0 | 19.2 | 43.0 | 64.5 | 30.7 | 185 | 8.0 |
| native mean ± sd | 200/200 | 43.0 ± 0.0 | 19.2 ± 0.0 | 43.0 ± 0.0 | 64.5 ± 0.0 | 30.7 ± 0.0 |  |  |
| H-ROS vlfm_hab_r1 | 200 | — | — | 41.5 | 63.5 | 30.5 | 183 | 8.8 |

Paired with H-ROS (vlfm_hab_r1; common episodes), native − H-ROS, percentage points:

| native | n | ΔSR@0.2 [95 % CI] | only native / only H-ROS @0.2 | McNemar p | ΔSR@0.1 [95 % CI] | ΔSPL@0.2 | Wilcoxon p |
| --- | --- | --- | --- | --- | --- | --- | --- |
| vlfm_r1 vs vlfm_hab_r1 | 200 | +1.0 [-3.5, +5.5] | 12 / 10 | 0.832 | +1.5 [-2.0, +5.5] | +0.2 | 0.710 |
| vlfm_r2 vs vlfm_hab_r1 | 200 | +1.0 [-3.5, +5.5] | 12 / 10 | 0.832 | +1.5 [-2.0, +5.5] | +0.2 | 0.710 |
| pooled vs vlfm_hab_r1 | 200 | +1.0 [-3.5, +5.5] | — / — | — | +1.5 [-2.0, +5.5] | +0.2 | 0.710 |

vlfm_r1: 43 STOPs at 0.1–0.2 m (failures natively, successes at 0.2 m); 25 episodes without STOP (step budget).

vlfm_r2: 43 STOPs at 0.1–0.2 m (failures natively, successes at 0.2 m); 25 episodes without STOP (step budget).

## ASCENT

| run | n | SR (native) | SPL (native) | SR@0.1 | SR@0.2 | SPL@0.2 | steps | collisions |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ascent_r1 | 200 | 48.5 | 21.8 | 48.5 | 73.5 | 33.2 | 199 | 13.1 |
| ascent_r2 | 200 | 48.5 | 21.8 | 48.5 | 73.5 | 33.2 | 199 | 13.1 |
| native mean ± sd | 200/200 | 48.5 ± 0.0 | 21.8 ± 0.0 | 48.5 ± 0.0 | 73.5 ± 0.0 | 33.2 ± 0.0 |  |  |
| H-ROS ascent_hab_r1 | 200 | — | — | 48.0 | 68.0 | 31.9 | 227 | 25.3 |

Paired with H-ROS (ascent_hab_r1; common episodes), native − H-ROS, percentage points:

| native | n | ΔSR@0.2 [95 % CI] | only native / only H-ROS @0.2 | McNemar p | ΔSR@0.1 [95 % CI] | ΔSPL@0.2 | Wilcoxon p |
| --- | --- | --- | --- | --- | --- | --- | --- |
| ascent_r1 vs ascent_hab_r1 | 200 | +5.5 [+0.5, +10.5] | 19 / 8 | 0.052 | +0.5 [-4.5, +5.0] | +1.3 | 0.679 |
| ascent_r2 vs ascent_hab_r1 | 200 | +5.5 [+0.5, +10.5] | 19 / 8 | 0.052 | +0.5 [-4.5, +5.0] | +1.3 | 0.679 |
| pooled vs ascent_hab_r1 | 200 | +5.5 [+0.5, +10.5] | — / — | — | +0.5 [-4.5, +5.0] | +1.3 | 0.679 |

ascent_r1: 50 STOPs at 0.1–0.2 m (failures natively, successes at 0.2 m); 0 episodes without STOP (step budget).

ascent_r2: 50 STOPs at 0.1–0.2 m (failures natively, successes at 0.2 m); 0 episodes without STOP (step budget).
