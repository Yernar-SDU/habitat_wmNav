# T3c — Frozen subset (200 episodes, 36 scenes): one row per condition

SR and SPL: mean ± sd over repeats; contacts and blocked forwards per episode, averaged over repeats; wedged and false-positive stops: episodes per repeat (range);
agreement and McNemar p: each repeat against Habitat C0 on identical episodes; ΔSR: paired difference to C0 of the per-episode success averaged over repeats, 95 % bootstrap CI (2000 resamples).

| condition | repeats | SR % per repeat | SR % | SPL % | contacts/ep | blocked/ep | wedged | false-positive stops | agree with C0 % | ΔSR vs C0 [95 % CI] | McNemar p vs C0 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Habitat C0 | 1 | 76.5 | 76.5 | 39.4 | — | — | — | 24 | — | — | — |
| Habitat C0 repeat | 1 | 74.5 | 74.5 | 38.5 | — | — | — | 24 | 94.0 | -2.0 [-5.5, +1.5] | 0.388 |
| Habitat, ApexNav ROS node | 2 | 69.0 / 68.0 | 68.5 ± 0.7 | 32.8 ± 0.0 | — | — | — | 38–40 | 84.5 | -8.0 [-12.8, -3.5] | 0.003–0.011 |
| Habitat, ROS node, synchronous | 2 | 74.5 / 73.0 | 73.8 ± 1.1 | 34.8 ± 0.0 | — | — | — | 29–32 | 84.5–85.0 | -2.8 [-8.0, +2.3] | 0.281–0.585 |
| Gz contact-abort executor | 1 | 53.5 | 53.5 | 30.1 | 17.2 | 16.9 | 54 | 35 | 70.0 | -23.0 [-29.5, -16.5] | <0.001 |
| Gz C2 (final executor) | 3 | 64.0 / 65.0 / 63.0 | 64.0 ± 1.0 | 32.8 ± 1.6 | 4.2 | 3.6 | 18–20 | 43–48 | 75.5–79.5 | -12.5 [-17.7, -7.3] | <0.001 |
| C2, exposure-matched | 3 | 64.0 / 65.0 / 66.5 | 65.2 ± 1.3 | 32.7 ± 0.6 | 3.9 | 3.4 | 16–18 | 43–45 | 73.5–76.5 | -11.3 [-17.2, -5.7] | <0.001–0.008 |
| C2-hr, Habitat renderer | 1 | 62.5 | 62.5 | 33.0 | 4.2 | 3.6 | 18 | 45 | 77.0 | -14.0 [-20.5, -7.5] | <0.001 |
| C2-ps, 1 observation/action | 3 | 71.5 / 75.0 / 71.5 | 72.7 ± 2.0 | 36.2 ± 0.8 | 2.7 | 2.2 | 10–14 | 37–39 | 79.5–82.0 | -3.8 [-8.7, +1.3] | 0.132–0.755 |
| C2-ps, synchronous release | 3 | 72.5 / 72.0 / 72.5 | 72.3 ± 0.3 | 35.4 ± 0.2 | 2.9 | 2.4 | 11–14 | 39–42 | 79.0–83.0 | -4.2 [-9.5, +0.8] | 0.200–0.280 |
| C3, slam_toolbox pose | 1 | 51.5 | 51.5 | 28.2 | 8.6 | 7.7 | 35 | 60 | 65.0 | -25.0 [-32.5, -17.5] | <0.001 |

## Paired steps between Gazebo conditions (percentage points, per-episode success averaged over repeats, 95 % bootstrap CI)

- C2-abort: +10.5 [+5.0, +15.8]
- ps-C2: +8.7 [+4.2, +13.0]
- exp-C2: +1.2 [-2.7, +4.8]
- hr-C2: -1.5 [-7.5, +4.2]
- C3-C2: -12.5 [-19.7, -5.7]
- hros-C0: -8.0 [-12.8, -3.5]
- hsync-hros: +5.3 [+1.0, +9.3]
- ps-hros: +4.2 [-0.4, +8.9]
- ysync-ps: -0.3 [-2.7, +1.8]
- ysync-hsync: -1.4 [-6.8, +3.6]
