# T3 — Frozen subset (200 episodes, 36 scenes), ApexNav: Habitat C0 vs Gazebo C2 (final executor, GT pose)

Each Gazebo repeat is summarised on its own valid records; paired columns use the episodes it shares with Habitat C0. The mean ± sd row treats each repeat as one draw. Incomplete repeats are marked with their n.

| condition | n | SR % [95 % CI] | SPL % [95 % CI] | SoftSPL % | DTG m | contacts/ep | blocked fwd/ep | wall s/ep | paired n | agree % | Hab-only / Gz-only | McNemar p | Wilcoxon p (SPL) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Habitat C0 | 200 | 76.5 [70.5, 82.5] | 39.4 [35.1, 43.5] | 42.4 | 1.14 | — | — | 61 | — | — | — | — | — |
| Habitat C0 repeat 1 | 200 | 74.5 [68.5, 80.5] | 38.5 [34.2, 42.5] | 41.4 | 1.55 | — | — | 65 | 200 | 94.0 | 8 / 4 | 0.388 | 0.563 |
| Gazebo C2 r1 | 200 | 64.0 [57.0, 70.5] | 32.4 [27.9, 36.6] | 37.8 | 3.52 | 3.7 | 3.2 | 266 | 200 | 76.5 | 36 / 11 | <0.001 | 0.003 |
| Gazebo C2 r2 | 200 | 65.0 [58.5, 71.5] | 34.5 [29.8, 38.9] | 38.7 | 4.17 | 4.7 | 4.1 | 276 | 200 | 79.5 | 32 / 9 | <0.001 | 0.044 |
| Gazebo C2 r3 | 200 | 63.0 [56.0, 69.5] | 31.5 [26.9, 35.8] | 36.2 | 3.49 | 4.3 | 3.5 | 274 | 200 | 75.5 | 38 / 11 | <0.001 | <0.001 |
| Gazebo C2 mean ± sd over repeats | 200/200/200 | 64.0 ± 1.0 | 32.8 ± 1.6 | 37.6 ± 1.3 | 3.7 ± 0.4 | 4.2 ± 0.5 | 3.6 ± 0.5 | 271.7 ± 5.4 | 200 | 60.5 (all repeats) | pooled ΔSR -12.5 | — | — |
| Gazebo C3 (slam pose) r1 | 200 | 51.5 [45.0, 58.5] | 28.2 [23.8, 32.6] | 34.1 | 4.51 | 8.6 | 7.7 | 271 | 200 | 65.0 | 60 / 10 | <0.001 | <0.001 |
| Gazebo, contact-abort executor (ablation) r1 | 200 | 53.5 [46.5, 60.5] | 30.1 [25.5, 34.8] | 36.8 | 4.96 | 17.2 | 16.9 | 226 | 200 | 70.0 | 53 / 7 | <0.001 | <0.001 |
| Gazebo C2, exposure-matched bridge r1 | 200 | 64.0 [57.0, 70.5] | 32.2 [28.0, 36.3] | 37.2 | 4.29 | 3.8 | 3.4 | 262 | 200 | 73.5 | 39 / 14 | <0.001 | 0.026 |
| Gazebo C2, exposure-matched bridge r2 | 200 | 65.0 [58.0, 72.0] | 33.4 [29.0, 37.9] | 38.4 | 3.36 | 4.4 | 3.9 | 265 | 200 | 76.5 | 35 / 12 | 0.001 | 0.041 |
| Gazebo C2, exposure-matched bridge r3 | 200 | 66.5 [60.0, 73.0] | 32.5 [28.5, 36.8] | 37.2 | 2.98 | 3.4 | 2.8 | 263 | 200 | 74.0 | 36 / 16 | 0.008 | 0.010 |
| Gazebo C2-hr, Habitat renderer (render swap) r1 | 200 | 62.5 [55.5, 69.0] | 33.0 [28.5, 37.6] | 36.9 | 4.59 | 4.2 | 3.6 | 284 | 200 | 77.0 | 37 / 9 | <0.001 | 0.002 |
| Gazebo C2-ps, one observation per step r1 | 200 | 71.5 [65.5, 77.5] | 36.3 [31.9, 40.4] | 39.6 | 2.88 | 2.8 | 2.2 | 285 | 200 | 82.0 | 23 / 13 | 0.132 | 0.247 |
| Gazebo C2-ps, one observation per step r2 | 200 | 75.0 [69.0, 80.5] | 37.0 [32.9, 41.0] | 40.1 | 2.78 | 2.7 | 2.1 | 283 | 200 | 79.5 | 22 / 19 | 0.755 | 0.164 |
| Gazebo C2-ps, one observation per step r3 | 200 | 71.5 [65.0, 78.0] | 35.3 [31.2, 39.7] | 39.7 | 2.29 | 2.8 | 2.3 | 292 | 200 | 80.0 | 25 / 15 | 0.154 | 0.116 |

# T4 — Per-category success on the paired episodes

| category | n (paired) | SR Habitat | SR Gazebo (mean of repeats) | per repeat | SPL Habitat | SPL Gazebo |
|---|---|---|---|---|---|---|
| bed | 34 | 88.2 | 77.5 | 79.4 / 79.4 / 73.5 | 50.8 | 42.8 |
| chair | 34 | 82.4 | 67.6 | 64.7 / 67.6 / 70.6 | 41.1 | 33.6 |
| plant | 33 | 51.5 | 44.4 | 45.5 / 42.4 / 45.5 | 18.5 | 16.1 |
| sofa | 33 | 81.8 | 68.7 | 63.6 / 72.7 / 69.7 | 44.8 | 37.3 |
| toilet | 33 | 84.8 | 65.7 | 63.6 / 60.6 / 72.7 | 47.7 | 33.2 |
| tv_monitor | 33 | 69.7 | 59.6 | 66.7 / 66.7 / 45.5 | 32.9 | 33.3 |

# T5 — Failure taxonomy on the subset

Habitat classes come from ApexNav's own `result` string (its `[stepout]/[stucking]/[no frontier] false negative` variants are folded into the bracketed class); Gazebo classes from the evaluator outcome and the planner's final state (`reach_object` → false-positive stop, `stucking`, `no_frontier`; step budget = 500 steps).

| failure class | Habitat C0 | Gazebo C2 (r1 / r2 / r3) | Gazebo C3 slam | Gz contact-abort | Gz C2 exposure-matched | Gz C2-hr Habitat render | Gz C2-ps 1 obs/step |
|---|---|---|---|---|---|---|---|
| success | 153 | 128 / 130 / 126 | 103 | 107 | 128 / 130 / 133 | 125 | 143 / 150 / 143 |
| false-positive stop | 24 | 48 / 43 / 45 | 60 | 35 | 44 / 45 / 43 | 45 | 37 / 39 / 39 |
| no frontier left | 7 | 0 / 0 / 0 | 1 | 0 | 0 / 0 / 0 | 1 | 0 / 0 / 0 |
| stuck (planner) | 4 | 13 / 15 / 12 | 23 | 53 | 15 / 12 / 13 | 10 | 6 / 2 / 6 |
| step budget exhausted | 11 | 11 / 12 / 16 | 12 | 5 | 13 / 12 / 11 | 19 | 13 / 9 / 12 |
| other / infeasible | 1 | 0 / 0 / 1 | 1 | 0 | 0 / 1 / 0 | 0 | 1 / 0 / 0 |
| *wedged episodes, any outcome (≥10 blocked fwd)* | — | 20 / 18 / 18 | 35 | 54 | 17 / 18 / 16 | 18 | 12 / 10 / 14 |
| **n** | 200 | 200 / 200 / 200 | 200 | 200 | 200 / 200 / 200 | 200 | 200 / 200 / 200 |

# T9 — Repeatability across Gazebo repeats

Pairwise outcome agreement (%) over the 200 episodes common to all repeats:

|  | r1 | r2 | r3 |
|---|---|---|---|
| r1 | — | 81.0 | 80.0 |
| r2 | 81.0 | — | 81.0 |
| r3 | 80.0 | 81.0 | — |

Episodes with identical outcome in all 3 repeats: 71.0 %; mean per-episode SPL sd across repeats: 10.6 points.
Agreement of each repeat with Habitat C0 on the same episodes: r1 76.5 %, r2 79.5 %, r3 75.5 % (n = 200).

Habitat C0 vs Habitat C0 repeat 1 (n = 200): outcome agreement 94.0 %, SR 76.5 vs 74.5 %, mean per-episode SPL sd 1.9 points (Gazebo repeats: pairwise agreement 80.7 %).

## T5b — Where the success-rate gap comes from (percentage points of the 200 episodes)

| class | Habitat C0 | Gazebo C2 r1 / r2 / r3 | Δ C2 mean − Habitat (pp) | Gazebo C3 | Δ C3 − Habitat (pp) |
|---|---|---|---|---|---|
| success | 153 | 128 / 130 / 126 | -12.5 | 103 | -25.0 |
| false-positive stop | 24 | 48 / 43 / 45 | +10.7 | 60 | +18.0 |
| no frontier left | 7 | 0 / 0 / 0 | -3.5 | 1 | -3.0 |
| stuck (planner) | 4 | 13 / 15 / 12 | +4.7 | 23 | +9.5 |
| step budget exhausted | 11 | 11 / 12 / 16 | +1.0 | 12 | +0.5 |
| other / infeasible | 1 | 0 / 0 / 1 | -0.3 | 1 | +0.0 |

# T7 — Pose source: ground truth (C2) vs slam_toolbox (C3)

Summary rows are in T3; here the paired comparison of C3 with each C2 repeat and the per-category success.

| comparison | n | SR A | SR B | agree % | A-only / B-only | McNemar p | Wilcoxon p (SPL) |
|---|---|---|---|---|---|---|---|
| C2 r1 (GT pose) vs C3 r1 (slam pose) | 200 | 64.0 | 51.5 | 69.5 | 43 / 18 | 0.002 | 0.073 |
| C2 r2 (GT pose) vs C3 r1 (slam pose) | 200 | 65.0 | 51.5 | 66.5 | 47 / 20 | 0.001 | 0.020 |
| C2 r3 (GT pose) vs C3 r1 (slam pose) | 200 | 63.0 | 51.5 | 67.5 | 44 / 21 | 0.006 | 0.085 |

| category | n | SR Habitat | SR C2 (mean of repeats) | SR C3 slam |
|---|---|---|---|---|
| bed | 34 | 88.2 | 77.5 | 61.8 |
| chair | 34 | 82.4 | 67.6 | 58.8 |
| plant | 33 | 51.5 | 44.4 | 39.4 |
| sofa | 33 | 81.8 | 68.7 | 63.6 |
| toilet | 33 | 84.8 | 65.7 | 33.3 |
| tv_monitor | 33 | 69.7 | 59.6 | 51.5 |
