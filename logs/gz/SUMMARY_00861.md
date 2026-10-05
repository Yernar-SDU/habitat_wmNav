# Scene 00861 (GLAQ4DNUx5U) — ApexNav, 28 episodes, generated 2026-09-15 05:46

## c2_gt_00861
```
logs/gz/c2_gt_00861: 28 episodes
ALL       {'n': 28, 'SR': 53.6, 'SPL': 29.8, 'SoftSPL': 32.7, 'DTG': 12.84, 'outcomes': {'success': 15, 'false_stop': 9, 'timeout': 4}, 'blocked': 12.1, 'steps': 219.1, 'path_m': 20.5, 'collisions': 12.39, 'stopped': 85.7, 'wall_s': 361.0, 'perc_timeouts': 383}
bed       {'n': 4, 'SR': 75.0, 'SPL': 57.3, 'SoftSPL': 57.9, 'DTG': 3.06, 'outcomes': {'success': 3, 'timeout': 1}, 'blocked': 0.2, 'steps': 220, 'path_m': 24.1, 'collisions': 0.5, 'stopped': 75.0, 'wall_s': 378.0, 'perc_timeouts': 55}
```
## c2p_gt_00861
```
logs/gz/c2p_gt_00861: 28 episodes
ALL       {'n': 28, 'SR': 92.9, 'SPL': 45.6, 'SoftSPL': 46.1, 'DTG': 0.67, 'outcomes': {'success': 26, 'false_stop': 2}, 'blocked': 0.1, 'steps': 206.7, 'path_m': 21.7, 'collisions': 0.39, 'stopped': 100.0, 'wall_s': 305.0, 'perc_timeouts': 0}
bed       {'n': 4, 'SR': 100.0, 'SPL': 54.3, 'SoftSPL': 54.0, 'DTG': 0.05, 'outcomes': {'success': 4}, 'blocked': 0, 'steps': 227.2, 'path_m': 23.0, 'collisions': 0, 'stopped': 100.0, 'wall_s': 332.0, 'perc_timeouts': 0}
```
## c2p_rep2_gt_00861
```
logs/gz/c2p_rep2_gt_00861: 28 episodes
ALL       {'n': 28, 'SR': 92.9, 'SPL': 51.0, 'SoftSPL': 55.7, 'DTG': 0.3, 'outcomes': {'success': 26, 'false_stop': 2}, 'blocked': 0.1, 'steps': 184.0, 'path_m': 19.0, 'collisions': 0.39, 'stopped': 100.0, 'wall_s': 274.0, 'perc_timeouts': 2}
bed       {'n': 4, 'SR': 75.0, 'SPL': 50.2, 'SoftSPL': 63.6, 'DTG': 1.61, 'outcomes': {'success': 3, 'false_stop': 1}, 'blocked': 0, 'steps': 152.2, 'path_m': 15.6, 'collisions': 0.25, 'stopped': 100.0, 'wall_s': 223.0, 'perc_timeouts': 0}
```
## Paired vs Habitat C0 (sliding off)
### c2_gt_00861
```
habitat episodes 28, gazebo episodes 28, paired 28
SR  habitat 85.7%  gazebo 53.6%  | agree 54% | habitat-only successes 11, gazebo-only 2 (McNemar discordant pairs)
SPL habitat 44.4%  gazebo 29.8%
```
### c2p_gt_00861
```
habitat episodes 28, gazebo episodes 28, paired 28
SR  habitat 85.7%  gazebo 92.9%  | agree 79% | habitat-only successes 2, gazebo-only 4 (McNemar discordant pairs)
SPL habitat 44.4%  gazebo 45.6%
```
### c2p_rep2_gt_00861
```
habitat episodes 28, gazebo episodes 28, paired 28
SR  habitat 85.7%  gazebo 92.9%  | agree 79% | habitat-only successes 2, gazebo-only 4 (McNemar discordant pairs)
SPL habitat 44.4%  gazebo 51.0%
```
## Progress-mode repeats (cross-run table)
```
episodes common to all runs: [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27]
idx cat        c2p_gt_00861               | c2p_rep2_gt_00861         
  0 toilet     OK  spl=0.49 n=285 c=  0 succes | OK  spl=0.33 n=422 c=  2 succes
  1 sofa       OK  spl=0.46 n=224 c=  0 succes | OK  spl=0.29 n=287 c=  0 succes
  2 bed        OK  spl=0.76 n= 60 c=  0 succes | OK  spl=0.75 n= 60 c=  0 succes
  3 tv_monitor OK  spl=0.38 n=162 c=  0 succes | no  spl=0.00 n= 76 c=  0 false_
  4 plant      OK  spl=0.67 n=170 c=  2 succes | OK  spl=0.70 n=170 c=  0 succes
  5 toilet     OK  spl=0.36 n=233 c=  0 succes | OK  spl=0.48 n=185 c=  0 succes
  6 sofa       OK  spl=0.60 n= 80 c=  0 succes | OK  spl=0.58 n= 81 c=  0 succes
  7 toilet     no  spl=0.00 n= 52 c=  0 false_ | OK  spl=0.67 n=174 c=  0 succes
  8 bed        OK  spl=0.51 n=263 c=  0 succes | no  spl=0.00 n=119 c=  0 false_
  9 tv_monitor no  spl=0.00 n=283 c=  0 false_ | OK  spl=0.56 n= 87 c=  0 succes
 10 sofa       OK  spl=0.62 n= 76 c=  0 succes | OK  spl=0.75 n= 72 c=  0 succes
 11 sofa       OK  spl=0.18 n=362 c=  2 succes | OK  spl=0.60 n=145 c=  0 succes
 12 tv_monitor OK  spl=0.47 n=311 c=  0 succes | OK  spl=0.37 n=356 c=  0 succes
 13 toilet     OK  spl=0.38 n=368 c=  0 succes | OK  spl=0.34 n=432 c=  2 succes
 14 plant      OK  spl=0.85 n=159 c=  0 succes | OK  spl=0.85 n=157 c=  0 succes
 15 bed        OK  spl=0.49 n=241 c=  0 succes | OK  spl=0.43 n=257 c=  1 succes
 16 chair      OK  spl=0.68 n= 72 c=  0 succes | OK  spl=0.75 n= 68 c=  0 succes
 17 bed        OK  spl=0.41 n=345 c=  0 succes | OK  spl=0.82 n=173 c=  0 succes
 18 chair      OK  spl=0.84 n= 77 c=  3 succes | OK  spl=0.79 n= 72 c=  0 succes
 19 plant      OK  spl=0.70 n=184 c=  0 succes | OK  spl=0.81 n=154 c=  0 succes
 20 plant      OK  spl=0.54 n=171 c=  0 succes | OK  spl=0.52 n=195 c=  4 succes
 21 chair      OK  spl=0.42 n=103 c=  2 succes | OK  spl=0.42 n=107 c=  2 succes
 22 chair      OK  spl=0.47 n=110 c=  0 succes | OK  spl=0.35 n=152 c=  0 succes
 23 tv_monitor OK  spl=0.18 n=456 c=  0 succes | OK  spl=0.25 n=367 c=  0 succes
 24 chair      OK  spl=0.28 n=261 c=  2 succes | OK  spl=0.19 n=308 c=  0 succes
 25 toilet     OK  spl=0.20 n=228 c=  0 succes | OK  spl=0.25 n=175 c=  0 succes
 26 sofa       OK  spl=0.31 n=266 c=  0 succes | OK  spl=0.65 n=162 c=  0 succes
 27 plant      OK  spl=0.53 n=186 c=  0 succes | OK  spl=0.75 n=140 c=  0 succes

over common episodes:
  c2p_gt_00861                       SR  92.9  SPL  45.6  steps  206.7  contacts   0.4
  c2p_rep2_gt_00861                  SR  92.9  SPL  51.0  steps  184.0  contacts   0.4
  outcome agreement across all runs: 24/28 episodes
```
