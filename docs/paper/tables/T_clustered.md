# Scene-clustered contrasts (200 episodes, 36 scenes)

ΔSR in points on repeat-averaged per-episode success; 95 % CI from a scene-level cluster bootstrap (4000 resamples); p from a scene-level sign-flip permutation test (20000 draws); Holm adjustment over the 15 main contrasts.

| contrast | repeats test/ref | ΔSR | 95 % CI (scenes) | 95 % CI (episodes) | p | p Holm |
|---|---|---|---|---|---|---|
| naive port: contact-abort vs C0 | 1/1 | -23.0 | [-29.7, -16.3] | [-30.0, -16.0] | 0.0000 | 0.0007 |
| executor: C2 vs contact-abort | 3/1 | +10.5 | [+5.7, +15.1] | [+5.0, +16.0] | 0.0003 | 0.0036 |
| cadence: C2-ps vs C2 | 3/3 | +8.7 | [+5.0, +12.5] | [+4.3, +13.2] | 0.0000 | 0.0007 |
| residual: C2-ps vs C0 | 3/1 | -3.8 | [-8.7, +0.8] | [-9.0, +1.3] | 0.1442 | 0.8813 |
| front end in Habitat: H-ROS vs C0 | 2/1 | -8.0 | [-13.0, -3.2] | [-12.8, -3.5] | 0.0046 | 0.0460 |
| sync release in Habitat: H-ROS-sync vs H-ROS | 2/2 | +5.3 | [+2.0, +8.5] | [+1.0, +9.5] | 0.0050 | 0.0460 |
| H-ROS-sync vs C0 | 2/1 | -2.8 | [-7.7, +1.8] | [-8.3, +2.5] | 0.3118 | 1.0000 |
| same front end, first-message release: C2-ps vs H-ROS | 3/2 | +4.2 | [-0.2, +8.6] | [-0.6, +8.8] | 0.0798 | 0.6388 |
| same front end, synchronous release: C2-ps-sync vs H-ROS-sync | 3/2 | -1.4 | [-6.0, +3.0] | [-6.8, +3.8] | 0.5729 | 1.0000 |
| sync release in Gazebo: C2-ps-sync vs C2-ps | 3/3 | -0.3 | [-2.6, +2.1] | [-2.7, +2.0] | 0.8951 | 1.0000 |
| C2-ps-sync vs C0 | 3/1 | -4.2 | [-9.3, +0.7] | [-9.5, +1.2] | 0.1259 | 0.8813 |
| exposure match: C2+exp vs C2 | 3/3 | +1.2 | [-2.6, +4.7] | [-2.7, +5.0] | 0.6060 | 1.0000 |
| Habitat renderer: C2-hr vs C2 | 1/3 | -1.5 | [-6.6, +3.5] | [-7.3, +4.2] | 0.6243 | 1.0000 |
| estimated pose: C3 vs C2 | 1/3 | -12.5 | [-19.7, -5.3] | [-19.5, -5.7] | 0.0022 | 0.0247 |
| C2 vs C0 | 3/1 | -12.5 | [-17.7, -7.7] | [-18.0, -7.2] | 0.0000 | 0.0007 |
| sensitivity: C2-ps vs mean of both C0 runs | 3/2 | -2.8 | [-7.2, +1.3] | [-7.8, +2.2] | 0.2119 |  |
| sensitivity: contact-abort vs mean of both C0 runs | 1/2 | -22.0 | [-28.9, -15.3] | [-28.7, -15.3] | 0.0000 |  |
| sensitivity: C2-ps-sync vs mean of both C0 runs | 3/2 | -3.2 | [-7.8, +1.2] | [-8.4, +2.1] | 0.1897 |  |

Self-agreement: Habitat ROS server 86.0, synchronous 96.5, C0 94.0; C2 pairwise [81.0, 80.0, 81.0]
