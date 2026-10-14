# T14 Wheeled body: ApexNav, cylinder (C2-ps) vs TurtleBot 4 with camera mast (C4-ps)

| episodes | n | C2-ps SR % (cylinder) | C4-ps SR % (TurtleBot) | ΔSR pp [95 % CI] | C2-ps SPL % | C4-ps SPL % |
|---|---|---|---|---|---|---|
| all episodes | 200 | 72.7 ± 2.0 | 60.8 ± 1.9 | -11.8 [-17.7, -6.3] | 36.2 ± 0.8 | 31.7 ± 0.2 |
| drivable shortest path | 173 | 73.8 ± 2.7 | 65.9 ± 2.5 | -7.9 [-13.3, -2.9] | 36.4 ± 1.0 | 33.9 ± 0.6 |
| blocked shortest path | 27 | 65.4 ± 4.3 | 28.4 ± 4.3 | -37.0 [-58.0, -14.8] | 35.2 ± 5.1 | 17.0 ± 3.5 |

Tip-overs per repeat: [2, 4, 2]; falls down a drop: [0, 0, 1]; wedged episodes C2-ps [12, 10, 14], C4-ps [34, 36, 33] (against walls [20, 17, 16], held at drops by the cliff guard [16, 17, 17]); climb blocks [772, 762, 743]; cliff blocks [644, 743, 637].
