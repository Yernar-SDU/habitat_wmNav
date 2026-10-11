# T13c Other agents and a wheeled body (compact, main paper)

| agent: comparison (episodes) | reference SR % | test SR % | ΔSR pp [95 % CI] | FP stops | wedged |
|---|---|---|---|---|---|
| ApexNav: Habitat → Gazebo | 69.0 | 72.7 ± 2.0 | +3.7 [-1.7, +9.2] | 40 → 37–39 | 10–14 |
| VLFM: Habitat → Gazebo | 63.5 | 67.0 ± 0.9 | +3.5 [-2.0, +9.2] | 28 → 27–29 | 9–10 |
| ASCENT: Habitat → Gazebo | 68.0 | 67.5 ± 2.2 | -0.5 [-6.8, +5.8] | 64 → 62–68 | 37–40 |
| ApexNav: cylinder → TurtleBot (200) | 72.7 | 64.8 ± 0.6 | -7.8 [-13.5, -2.2] | 37–39 → 33–43 | 10–14 → 23–26 |
| of which drivable path (173) | 73.8 | 69.6 ± 0.9 | -4.2 [-9.2, +1.0] |  |  |
| of which a step on the path (27) | 65.4 | 34.6 ± 2.1 | -30.9 [-50.6, -9.9] |  |  |

Reference / test: Habitat (the agent's process through the Habitat ROS server) / Gazebo C2-ps (cylinder, one observation per action), and cylinder C2-ps / TurtleBot 4 C4-ps for ApexNav. Test SR mean ± sd over repeats; ΔSR paired over episodes, per-episode success averaged over repeats. FP stops and wedged episodes per repeat (range).
