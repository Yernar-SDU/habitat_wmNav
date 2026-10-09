# T13 Transfer across agents (frozen subset, n = 200)

| agent | Habitat SR % (native) | Habitat SPL % | Gz repeats | Gz SR % (mean ± sd) | Gz SPL % | ΔSR pp [95 % CI] | agree % per repeat | McNemar p per repeat | FP stops Hab → Gz | wedged eps | contacts/ep |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ApexNav | 69.0 (76.5) | 32.7 | 3 | 72.7 ± 2.0 | 36.2 ± 0.8 | +3.7 [-1.7, +9.2] | 78.5 / 78.0 / 79.5 | 0.542 / 0.096 / 0.533 | 40 → 37 / 39 / 39 | 12 / 10 / 14 | 2.7 |
| VLFM | 63.5 | 30.5 | 3 | 67.0 ± 0.9 | 35.4 ± 0.3 | +3.5 [-2.0, +9.2] | 79.0 / 77.5 / 80.0 | 0.280 / 0.551 / 0.268 | 28 → 29 / 27 / 29 | 10 / 9 / 9 | 2.6 |
| ASCENT | pending | pending | 1 | 65.0 | 31.2 | pending | — | — | — → 68 | 40 | 8.4 |

Habitat = the agent's own process through the Habitat ROS server (one observation per action); native habitat-lab C0 in parentheses where it exists. Gazebo = C2-ps (cylinder robot, one observation per action, progress-blocking executor). ΔSR = Gazebo − Habitat, per-episode success averaged over repeats, 95 % bootstrap CI over the 200 episodes.

Pending: ASCENT Habitat server: not started; ASCENT C2-ps: ascent_c2s_subset200_r2 (11/200)
