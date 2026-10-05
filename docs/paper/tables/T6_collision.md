# T6 — Collision-model ablation (22 episodes on scenes 00815, 00821, 00861, progress executor, GT pose, 3 repeats each)

The baseline rows are the same episodes taken from the three subset repeats. Wedged = episodes with ≥ 10 blocked forwards.

| collision model (3 repeats) | n/repeat | SR % | SPL % | contacts/ep | blocked/ep | wedged/repeat | agree Hab % | Hab-only / Gz-only |
|---|---|---|---|---|---|---|---|---|
| Habitat C0 (reference) | 22 | 77.3 | 37.4 | — | — | — | — | — |
| decimated mesh, r 0.18 m, clearance 0.10 m (baseline) | 22/22/22 | 78.8 ± 10.5 | 43.3 ± 5.7 | 1.2 ± 1.2 | 0.9 ± 1.1 | 0.7 ± 1.2 | 80.3 | 6 / 7 |
| full-res mesh, r 0.18 m, clearance 0.20 m | 22/22/22 | 77.3 ± 7.9 | 43.1 ± 6.4 | 1.4 ± 1.3 | 1.0 ± 1.0 | 0.3 ± 0.6 | 81.8 | 6 / 6 |
| full-res mesh, r 0.23 m (navmesh radius), clearance 0.20 m | 22/22/22 | 66.7 ± 10.5 | 36.8 ± 5.8 | 4.6 ± 1.4 | 2.8 ± 0.9 | 2.3 ± 0.6 | 77.3 | 11 / 4 |
