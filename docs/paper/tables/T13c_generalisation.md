# T13c Other agents and a wheeled body (compact, main paper)

| agent: comparison (episodes) | reference SR % | test SR % | ΔSR pp [95 % CI] | FP stops | wedged |
|---|---|---|---|---|---|
| ApexNav: Habitat → Gazebo | 68.5 | 72.7 ± 2.0 | +4.2 [-0.4, +8.9] | 40 → 37–39 | 10–14 |
| VLFM: Habitat → Gazebo | 63.5 | 67.0 ± 0.9 | +3.5 [-2.0, +9.2] | 28 → 27–29 | 9–10 |
| ASCENT: Habitat → Gazebo | 68.0 | 67.5 ± 2.2 | -0.5 [-6.8, +5.8] | 64 → 62–68 | 37–40 |
| ApexNav: cylinder → TurtleBot (200) | 72.7 | 60.8 ± 1.9 | -11.8 [-17.7, -6.3] | 37–39 → 40–42 | 10–14 → 16–20 (+16–17) |
| of which drivable path (173) | 73.8 | 65.9 ± 2.5 | -7.9 [-13.3, -2.9] |  |  |
| of which a step on the path (27) | 65.4 | 28.4 ± 4.3 | -37.0 [-58.0, -14.8] |  |  |

Reference / test: Habitat (the agent's process through the Habitat ROS server) / Gazebo C2-ps (cylinder, one observation per action), and cylinder C2-ps / TurtleBot 4 C4-ps for ApexNav. Test SR mean ± sd over repeats; ΔSR paired over episodes, per-episode success averaged over repeats. FP stops and wedged episodes per repeat (range).
