# Scene-clustered contrasts (200 episodes, 36 scenes)

ΔSR in points on repeat-averaged per-episode success; 95 % CI from a scene-level cluster bootstrap (4000 resamples); p from a scene-level sign-flip permutation test (20000 draws); Holm adjustment over the main contrasts.

| contrast | repeats test/ref | ΔSR | 95 % CI (scenes) | 95 % CI (episodes) | p | p Holm |
|---|---|---|---|---|---|---|
| naive port: contact-abort vs C0 | 1/1 | -23.0 | [-29.7, -16.3] | [-30.0, -16.0] | 0.0000 | 0.0010 |
| executor: C2 vs contact-abort | 3/1 | +10.5 | [+5.7, +15.1] | [+5.0, +16.0] | 0.0003 | 0.0048 |
| cadence: C2-ps vs C2 | 3/3 | +8.7 | [+5.0, +12.5] | [+4.3, +13.2] | 0.0000 | 0.0010 |
| residual: C2-ps vs C0 | 3/1 | -3.8 | [-8.7, +0.8] | [-9.0, +1.3] | 0.1442 | 1.0000 |
| front end in Habitat: H-ROS vs C0 | 2/1 | -8.0 | [-13.0, -3.2] | [-12.8, -3.5] | 0.0046 | 0.0598 |
| sync release in Habitat: H-ROS-sync vs H-ROS | 2/2 | +5.3 | [+2.0, +8.5] | [+1.0, +9.5] | 0.0050 | 0.0606 |
| H-ROS-sync vs C0 | 2/1 | -2.8 | [-7.7, +1.8] | [-8.3, +2.5] | 0.3118 | 1.0000 |
| same front end, first-message release: C2-ps vs H-ROS | 3/2 | +4.2 | [-0.2, +8.6] | [-0.6, +8.8] | 0.0798 | 0.7186 |
| same front end, synchronous release: C2-ps-sync vs H-ROS-sync | 3/2 | -1.4 | [-6.0, +3.0] | [-6.8, +3.8] | 0.5729 | 1.0000 |
| sync release in Gazebo: C2-ps-sync vs C2-ps | 3/3 | -0.3 | [-2.6, +2.1] | [-2.7, +2.0] | 0.8951 | 1.0000 |
| C2-ps-sync vs C0 | 3/1 | -4.2 | [-9.3, +0.7] | [-9.5, +1.2] | 0.1259 | 1.0000 |
| exposure match: C2+exp vs C2 | 3/3 | +1.2 | [-2.6, +4.7] | [-2.7, +5.0] | 0.6060 | 1.0000 |
| Habitat renderer: C2-hr vs C2 | 1/3 | -1.5 | [-6.6, +3.5] | [-7.3, +4.2] | 0.6243 | 1.0000 |
| estimated pose: C3 vs C2 | 1/3 | -12.5 | [-19.7, -5.3] | [-19.5, -5.7] | 0.0022 | 0.0337 |
| C2 vs C0 | 3/1 | -12.5 | [-17.7, -7.7] | [-18.0, -7.2] | 0.0000 | 0.0010 |
| cadence under contact-abort: contact-abort-ps vs contact-abort | 2/1 | +8.3 | [+2.4, +14.0] | [+1.8, +14.5] | 0.0134 | 0.1474 |
| executor under one observation per action: C2-ps vs contact-abort-ps | 3/2 | +10.9 | [+6.5, +15.8] | [+6.3, +15.6] | 0.0001 | 0.0017 |
| contact-abort-ps vs C0 | 2/1 | -14.8 | [-21.0, -8.8] | [-21.0, -8.3] | 0.0000 | 0.0010 |
| radius 0.23 m: C2-ps-r23 vs C2-ps | 2/3 | -4.2 | [-8.1, +0.1] | [-8.0, -0.4] | 0.0657 | 0.6575 |
| C2-ps-r23 vs C0 | 2/1 | -8.0 | [-12.9, -3.2] | [-13.5, -2.5] | 0.0033 | 0.0462 |
| interaction executor x cadence | 2/1 | +0.4 | [-5.4, +6.3] | [-5.6, +6.4] | 0.9155 | 1.0000 |
| sensitivity: C2-ps vs mean of both C0 runs | 3/2 | -2.8 | [-7.2, +1.3] | [-7.8, +2.2] | 0.2119 |  |
| sensitivity: contact-abort vs mean of both C0 runs | 1/2 | -22.0 | [-28.9, -15.3] | [-28.7, -15.3] | 0.0000 |  |
| sensitivity: C2-ps-sync vs mean of both C0 runs | 3/2 | -3.2 | [-7.8, +1.2] | [-8.4, +2.1] | 0.1897 |  |

Self-agreement: Habitat ROS server 86.0, synchronous 96.5, C0 94.0; C2 pairwise [81.0, 80.0, 81.0]
