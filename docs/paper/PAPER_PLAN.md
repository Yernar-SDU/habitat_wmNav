# Paper plan — "Does It Survive Physics? A Habitat-to-Gazebo Study of VLM Object Navigation"

Status: living document, started 15 Sep 2026 while the week-2 runs are in progress. Numbers marked *prelim* change as runs
complete; every table/figure names its data source so it can be regenerated. Target: RA-L with IROS 2027 option
(deadline ≈ 1 Mar 2027). Companion documents: `GAZEBO_TRACK_PLAN.md` (protocol, conditions, timeline), `SETUP_NOTES.md`
(chronological evidence), `logs/gz/SUMMARY_00861.md` (scene-00861 tables).

## 1. Thesis and contributions

**Thesis (final wording, 29 Sep 2026 review; numbers in `tables/T3c_headline.md`).** A naive port (contact-abort executor) is 23.0
SR points below Habitat (53.5 vs 76.5 %). The gap has three parts, none of which is rendering: (1) *executor semantics* +10.5
[5.0, 15.8] (39.3 on scene 00861) — blocked move changes nothing, navmesh height following; (2) *perception cadence* +8.7
[4.2, 13.0] — one observation per action (C2-ps 72.7 ± 2.0 % over three repeats) instead of ≈5 frames per action; (3) a remainder
of 3.8 points, not significant (paired CI [−8.7, +1.3]), consistent with the ROS front end (H-ROS −7.5; Gazebo vs H-ROS +3.7 n.s.). Rendering is excluded causally (exposure-matched +1.2 [−2.7, 4.8];
Habitat renderer −1.5 [−7.5, 4.2]). Estimated pose costs a further 12.5 [−19.7, −5.7]. The decomposition is sequential.
Identical episodes flip in ≈19 % of Gazebo repeats vs 6 % in Habitat; condition means are stable to ≈1 point; 00861 is one of
5/36 scenes where Gazebo beats Habitat.

**Contributions (draft wording).**
- C1 *Benchmark and pipeline*: an open, reproducible Habitat→Gazebo transfer benchmark for ObjectNav — HM3D scene converter,
  a Habitat-equivalent robot (HabitatBot), a discrete-protocol evaluator with metric parity (geodesic success/SPL identical to
  habitat-lab), validity filtering and a two-slot lockstep runner. ApexNav runs unmodified through ROS 2 in both simulators.
- C2 *Decomposition*: paired, repeated measurements isolating executor semantics (contact-abort vs progress+return), collision
  model (mesh resolution, body radius/clearance), rendering (E-B at the VLM-output level), pose source (GT vs slam_toolbox),
  and later dynamics/latency. Headline: executor semantics alone move SR by ~40 points on scene 00861 (53.6 → 92.9 vs Habitat
  85.7); rendering shifts BLIP-2 ITM scores by +0.02 with r = 0.97 and changes detector outputs on 1/3 of poses but does not
  change outcomes systematically.
- C3 *Methodology for physics-grounded VLM-nav evaluation*: repeats are mandatory (a real-time ROS planner diverges run to run:
  identical episodes flip outcome in 4/28 cases at ~90 % SR); episode-level validity filters for infrastructure faults; an
  executor contract ("blocked → return to pre-action pose", navmesh height following) that we argue should be the standard
  for discrete-action VLM agents on physical platforms.
- ~~C4 cross-method transfer (WMNav, VLFM)~~ — **decision 19 Sep 2026 (user): WMNav is out of Paper 1**; one agent family, WMNav/VLFM are follow-up work.

## 2. Paper structure (RA-L, 8 pages + refs)

*Superseded on 11 Nov 2026 by "Restructure (9–11 Nov 2026)" at the end of this file (current sections and float inventory). §3–§4
below stay as the inventory of data sources; their T/F numbers are source names, not the printed numbers.*

1. Introduction — the kinematic-benchmark gap; why VLM agents specifically (they emit discrete actions + stop decisions from
   detector/ITM thresholds; their failure modes are perception-side and interact with physics through the executor).
2. Related work — ObjectNav benchmarks (Habitat, HM3D/MP3D), VLM zero-shot ObjectNav (VLFM, ApexNav, WMNav, InstructNav…),
   sim-to-sim / sim-to-real studies (Habitat-Sim vs iGibson, Kadian et al. 2020 sliding, RoboTHOR), ROS 2 + Gazebo ObjectNav
   ports, evaluation-methodology papers (variance, repeats).
3. Benchmark construction — scene pipeline (GLB → Z-up world, decimated collision mesh, navmesh recomputed with the agent
   parameters), HabitatBot (hovering upright body, velocity control, contact sensor, camera at 0.88 m / 79° HFoV), protocol
   nodes (bridge, evaluator, ROS topics identical to ApexNav's Habitat mode), metrics parity proof, infrastructure lessons
   (§4.6 of notes) as an appendix.
4. Executor semantics — the three executor variants, the replay harness, and the jam/ride-up/floor-height phenomena with
   frames (Fig. 3); the final contract.
5. Experiments — conditions C0–C3 (+E-B), frozen 200-episode subset, repeats, statistics.
6. Results — Tables 1–4, Figures 4–7; failure taxonomy; per-category analysis; variance.
7. Discussion — what transfers and what does not; recommendations for reporting VLM-nav results; limitations (one method
   family — WMNav is follow-up work; GT pose for the headline; hovering body rather than wheels; HM3D scan artefacts).
8. Conclusion.

## 3. Tables

| # | Table | Rows × columns | Data source | Status |
|---|---|---|---|---|
| T1 | Benchmark parity checklist | Habitat vs Gazebo: step sizes, sensor, success rule, geodesic, sliding, height following | `GAZEBO_TRACK_PLAN.md` §2/§4, metric-parity check in `SETUP_NOTES.md` (2026-09-14) | drafted as §3.6 in `draft_sections.md` |
| T2 | Scene 00861, executor conditions | {Habitat C0, C1 sliding on, Gz contact-abort, Gz final, Gz final repeat} × {SR, SPL, SoftSPL, contacts/ep, blocked/ep, agreement with C0, McNemar discordant} | `analysis/paper_tables.py` → `docs/paper/tables/T2_scene00861.md` (with C1, McNemar, Wilcoxon, taxonomy, repeat agreement) | **generated** |
| T3 | Frozen subset, headline | {Habitat C0, Gz C2 r1, r2, r3, mean±sd} × {SR, SPL, SoftSPL, DTG, contacts, blocked, wall-time/ep} with 95 % bootstrap CIs; paired agreement and McNemar vs C0 | `analysis/paper_tables.py` → `docs/paper/tables/T3_subset.md` (T3/T4/T5/T9 + `paired_subset.csv`, `numbers.json`); re-run at each milestone | **generated** (r1–r3 complete, C3 row) |
| T4 | Per-category results on the subset | 6 categories × {n, SR hab, SR gz, SPL hab, SPL gz} | same | **generated** |
| T5 | Failure taxonomy | {false positive, false negative/no frontier, timeout/exploration, step-out, wedge/blocked, infra-invalid} × {Habitat, Gz contact, Gz final} counts | ApexNav `result` field (record.txt) + evaluator outcome classes (`aggregate.outcome`) | **generated** (+T5b gap composition) |
| T6 | Collision-model ablation (3 scenes, 22 eps, 3 repeats) | {decimated r0.18, full-res + c20, full-res + r0.23} × {SR, SPL, contacts, blocked} | `logs/gz/c2p_col3_*` + baseline from `c2p_subset200_r*` | **generated** (`T6_collision.md`) |
| T7 | Pose source | GT vs slam_toolbox (C3) on the subset | `logs/gz/c3p_subset200_r1` | **generated** (in `T3_subset.md`) |
| T8 | Renderer A/B (E-B) | 20 scenes × 12 poses: SSIM, MAD, BLIP-2 cosine corr/shift (raw and brightness-matched), YOLO label-set agreement | `logs/eb/subset20/*/pairs.json`, `analysis/render_parity.py` | **generated** (`T8_renderer.md`) |
| T9 | Repeatability | pairwise outcome agreement and SPL sd across the 3 Gazebo repeats (and Habitat repeat if run) | `analysis/repeats.py` | **generated** (Habitat repeat pending) |
| A1 | Infrastructure faults and their episode-level filters (appendix) | fault, symptom, detector, fix, episodes affected | `SETUP_NOTES.md` | ready |

## 4. Figures

| # | Figure | Content | Data / script | Status |
|---|---|---|---|---|
| F1 | System overview | Habitat and Gazebo side by side sharing the planner container over ROS 2; HabitatBot; evaluator/bridge; identical topic contract | `docs/paper/make_fig_overview.py` → `figures/fig1_overview.*` | **draft rendered** (15 Sep) |
| F2 | Scene/episode matching | HM3D scene rendered in Habitat and in Gazebo (unlit) at the same pose + navmesh overlay + start/goal | `logs/eb/00861*/pair_*.png`, `render_parity.py --poses` | material ready |
| F3 | Executor phenomena | (a) contact-abort wedge: robot pressed against a wall, 25 blocked forwards; (b) ride-up: pitch 76° after 18 pushes; (c) raised-floor block vs floor following (frames + z trace); (d) final contract diagram | `docs/paper/make_fig_executor.py` → `figures/fig3_executor.*` (wedge frame + GT trajectory + action strip; ride-up sketch from the wall-test numbers; blocked-forward tiers + stairs frame; contract flow) | **draft rendered** (15 Sep); (b) needs a real z/pitch trace from a wall-test rerun in a GPU gap |
| F4 | Per-episode outcome matrix + SR/SPL bars, scene 00861 | 4 conditions × 28 episodes; bars with bootstrap CIs | `docs/paper/make_prelim_figures.py` → `figures/figA_00861_outcomes.*` | **rendered** (figA, 28 eps, 4 conditions) |
| F5 | Subset per-category SR, Habitat vs Gazebo | paired bars (n per category) | same script → `figB_subset_per_category.*` | **rendered** (figB, 200 pairs, 3 repeats) |
| F6 | Agreement / discordance | 2×2 outcome contingency (Habitat × Gazebo) per repeat + episode-level SPL scatter (Habitat vs Gazebo, one point per episode, colour = category) | `pair_subset.py --csv` | **rendered** `fig6_agreement.*` |
| F7 | Repeatability | fraction of episodes with identical outcome across k repeats; SPL sd vs mean; example episode with 5 distinct outcomes (00861 ep 3) | `repeats.py` | **rendered** `fig7_repeatability.*` |
| F8 | Renderer A/B | Habitat vs Gazebo render pairs incl. the "window → tv" false-positive pose; BLIP-2 cosine scatter (raw / brightness-matched); YOLO label overlap | `logs/eb/subset20`, `logs/eb/00861_falsestops` | **rendered** `fig8_renderer.*` |
| F9 | Failure taxonomy | stacked bars per condition | T5 data | **rendered** `fig9_taxonomy.*` (contact-abort column when the run completes) |
| F10 | Collision-model ablation | blocked forwards and SR per variant with CIs | T6 data | **rendered** `fig10_collision.*` |
| F12 | Per-scene gap | ΔSR per scene (C2 mean − Habitat, C3 − Habitat), sorted, n per scene | `make_result_figures.py` → `fig12_per_scene.*` | **rendered** |
| F11 | Step timing | per-step wall time decomposition (execute, perception sync, plan wait) Habitat vs Gazebo; perception latency distribution | evaluator `actions` arrays; Habitat `time_s` per episode | **rendered** `fig11_timing.*` |

## 5. Statistics (fixed in advance)

- Primary: paired comparison on identical episodes — McNemar exact test on success (report discordant counts), Wilcoxon
  signed-rank on SPL; 95 % bootstrap CIs (2000 resamples) for SR/SPL means. Effect sizes: SR difference in points with CI.
- Repeats: k = 3 Gazebo repeats; report per-repeat numbers and the mean ± sd; agreement matrices; treat a single run as one
  draw, never as the condition's value.
- Validity: episodes are excluded only by pre-registered infrastructure rules (frozen RGB, ≥3 perception stalls after a 5-step
  grace, planner never acting); excluded episodes are rerun until every subset episode has a valid record; counts reported in A1.
- Multiple comparisons: the decomposition tests are few (5–6 conditions); report unadjusted p with Holm-adjusted flags.

## 6. Numbers in hand (19 Sep 2026; all tables in `docs/paper/tables/`)

- Scene 00861 (28 eps): Habitat C0 85.7 / 44.4; C1 sliding on 75.0 / 36.1; Gazebo contact-abort 53.6 / 29.8 (9 wedges); Gazebo final
  92.9 / 45.6 and repeat 92.9 / 51.0 (agreement 24/28; vs C0 McNemar p = 0.69).
- Frozen subset (200 eps, 36 scenes): Habitat C0 76.5 / 39.4 / SoftSPL 42.4 / DTG 1.14. Gazebo C2 (final executor, GT pose) r1–r3:
  64.0 / 65.0 / 63.0 SR, 32.4 / 34.5 / 31.5 SPL → 64.0 ± 1.0 / 32.8 ± 1.6; agreement with C0 76–80 %; Hab-only 32–38 vs Gz-only
  9–11 (McNemar p < 0.001 each); contacts 4.2, blocked 3.6 per episode; 18–20 wedged episodes per repeat. Gap composition
  (pp): false-positive stops +10.7, planner-stuck +4.7, step budget +1.0, no-frontier −3.5. Per category all drop (toilet −19,
  chair −15, sofa −13, bed −11, tv −10, plant −7). Per scene: below on 28, above on 5, equal on 3; scene-level Spearman 0.61.
- Repeatability: Gazebo pairwise agreement 80–81 %; identical in all 3 repeats 71 % (98 always solved, 44 never, 58 mixed);
  per-episode SPL sd 10.6 points; run-level SR sd 1.0. **Habitat repeat (19 Sep): SR 74.5 / SPL 38.5, agreement with the first
  Habitat run 94.0 % (8 vs 4 discordant, McNemar p = 0.39), SPL sd 1.9 points** → two thirds of Gazebo's flip rate comes from
  the physical loop; Habitat–Gazebo disagreement (20–24 %) is well above Habitat's own 6 % floor.
- C3 slam pose: 51.5 / 28.2; vs C2 repeats agreement 66–70 %, p ≤ 0.006; contacts 8.6, blocked 7.7, 35 wedged, 60 FP stops.
- Collision ablation (22 eps, 3 scenes, 3 repeats): decimated baseline 78.8 ± 10.5 / 43.3; full-res + clearance 0.20 77.3 ± 7.9 /
  43.1; full-res + r 0.23 66.7 ± 10.5 / 36.8 with 4.6 contacts; Habitat 77.3 on these episodes (no gap on these scenes).
- Renderer (20 scenes × 12 poses): SSIM 0.65 → 0.86 after a global brightness gain of 1.65; MAD 58 → 11; BLIP-2 |Δcos| 0.022 →
  0.011, r 0.87 → 0.91, mean shift +0.018 → +0.004; YOLO label sets identical on 52 % of poses (Jaccard 0.70).
- Timing: Gazebo 266 s / 172 steps per episode (1.5 s/step) vs Habitat 61 s; perception wait median 0.1 s, cap (15 s) on 0.1 % of steps.
- Infrastructure: zero quarantined records in the ten complete runs; all quarantines were in the 00861 development runs.

## 7. Experiments still to run (19 Sep 2026)

| Item | Purpose | Est. wall time | Status |
|---|---|---|---|
| Habitat C0 repeat on the subset (planner1) | Habitat-side repeatability for T9 / §7.4 | 3.5 h (3 watchdog recoveries) | **done 19 Sep 12:35**: 74.5 / 38.5, agreement 94 % — in T3, T9 text, §6.5, §7.4, abstract |
| Contact-abort executor on the full subset, 1 repeat (`c2c_subset200_r1`) | executor effect at scale for T5/F9, §4.2 | 8.3 h | **done 19 Sep 17:16**: 53.5 / 30.1, 54 wedged, agreement with Habitat 70 % — in T3, T5, F9, §1/§4.2/§6.4/§7.1/§8/abstract |
| **C2 with exposure-matched bridge** (gain ≈ 1.65 applied to RGB before the perception stack), ≥ 1 repeat | causal test of the rendering explanation for the false-positive excess (§7.3) | ~10 h / repeat | **done 21 Sep 04:48**: 64.0 / 65.0 / 66.5 % (65.2 ± 1.3), identical to baseline; in T3/T5/F9, §6.8 (`week4_driver.sh`: waits for week 3, 1-episode brightness smoke check, then `c2g_subset200_r1..r3`); bridge `rgb_gain` param, launch arg, `RGB_GAIN` env implemented 19 Sep |
| **Render swap (C2-hr)**: Gazebo physics + Habitat renderer at the robot pose (`render_server.py`, `RENDER_SWAP=1`), r1–r2 | separates renderer appearance from viewpoint divergence (§7.3) | ~10 h / repeat | **r1 done 21 Sep 15:23**: 62.5 / 33.0, FP 45, wedged 18 — baseline reproduced; r2 cancelled (null result, GPU given to the cadence test) |
| **Perception cadence (C2-ps)**: bridge `publish_mode=per_step`, one observation per action | apportion the residual between cadence and viewpoint divergence (§7.3) | ~10.5 h / repeat | **done 22 Sep 12:18** (r1 71.5 / 36.3, r2 75.0 / 37.0 → 73.2 ± 2.5; FP 37–39, stuck 2–6, wedged 10–12) — recovers 9 of 12.5 points, n.s. vs Habitat |
| Trajectory replay (Gazebo paths replayed in Habitat) | attribute the remaining 5 points to viewpoint divergence | ~3 h host | proposed (follow-up unless time permits) |
| Wall-test rerun with pitch/z trace (spare sim, domain 3) | real trace for Fig. 3(b) | 10 min | GPU gap after week 5 |
| Habitat C1 (sliding on) on the subset | context row for T3 (optional) | 2.5 h | optional |
| C4/C5 velocity mode, C6 async | dynamics/latency axis | later | follow-up paper |
| ~~WMNav port + runs (C4)~~ | second agent family | — | **out of Paper 1** (user, 19 Sep 2026); follow-up |

## 8. Writing tasks

- §3 (benchmark) and §4 (executor semantics) drafted 15 Sep in `docs/paper/draft_sections.md`; refresh [prelim] numbers at milestones.
- §1 (introduction), §2 (related work, five subsections) and Table 1 (parity checklist, §3.6) drafted 15 Sep evening; §5 and
  Appendix A drafted 15 Sep afternoon. Bibliography `docs/paper/refs.bib` (46 entries keyed to the `[key]` placeholders;
  entries marked VERIFY have a verified arXiv id but an unchecked title/author — resolve before submission).
- 15 Sep evening: §6 skeleton, §7 Discussion (6 subsections), §8 Conclusion and the abstract drafted with [prelim] numbers; F1 and F3
  rendered as drafts. Table pipeline: `~/miniconda3/envs/apexnav/bin/python gazebo_track/analysis/paper_tables.py` writes
  `docs/paper/tables/`; figures: `make_prelim_figures.py`, `make_fig_overview.py`, `make_fig_executor.py` (same interpreter).
- 19 Sep: §6 written in full from the generated tables; §1 findings, §7 (seven subsections), §8 and abstract rewritten on the
  revised thesis; F6–F12 rendered by `docs/paper/make_result_figures.py`.
- 19 Sep (later): bibliography fully verified (arXiv / MDPI / Springer; key `sliding2025` renamed `monaci2025imagenav` — its
  content did not support the sliding claim, §2.3 reworded); Fig. 2 rendered (`make_fig_matching.py`); **LaTeX manuscript
  builds**: `python3 docs/paper/latex/build_tex.py && (cd docs/paper/latex && ~/miniconda3/envs/tex/bin/tectonic main.tex)`
  converts the Markdown master + generated tables into IEEEtran (journal) `main.tex`, with `\ref`-based figure/table numbers,
  untitled figure copies (`NOTITLE=1 FIGDIR=docs/paper/latex/figures`), IEEEtran bibliography — 13 pages, 0 undefined refs.
- 19 Sep 11:30 **page budget met**: main paper 10 pages (RA-L 8 + 2), supplement 5 pages (`supplementary.tex`, built by the same
  script). In the supplement: Tables S1 per-category, S2 pose source, S3 renderer per scene, S4 parity checklist, S5 infrastructure
  faults; Figs. S1 (00861 outcome matrix), S2 (per-category bars), S3 (timing), S4 (scene matching). Main text cites them as S-numbers
  (mapping `SUPP_FIGS`/`SUPP_TABS` in `build_tex.py`). Wide tables pruned (`DROP_COLS`), single-column variants `fig7/9/10/11_*_col`,
  §2 cut 816 → 603 words, §7.4–7.5 tightened, Fig. 1/3 at 0.8/0.82 text width.
- 20 Sep: Habitat repeat, contact-abort subset run and exposure-matched r1/r2 folded in (§1, §4.2, §6.4, §6.5, §6.8, §7.1, §7.3,
  §7.4, §8, abstract); supplement grew to S1–S6 tables and S1–S5 figures (collision-ablation figure and repeat matrix moved there);
  main paper 10 pages, supplement 7.
- Videos (21 Sep): `docs/paper/make_videos.py` → `docs/paper/videos/*.mp4` (wedge vs contract, false-positive stop baseline vs
  exposure-matched, render swap); supplementary-material candidates. Full-rate egocentric/chase videos: dedicated run after week 5.
- 21 Sep: exposure r3 and render-swap r1 folded in (rendering excluded); Fig. 12 moved to the supplement (S6); reading page
  republished. Week 6 (`gz-week6`, per-step perception cadence `c2s_subset200_r1`) launched 15:31 after a smoke-check-caught
  ordering bug (evaluator now publishes `/evaluator/observe`).
- 22 Sep 03:00: cadence r1 folded into §6.8 ("Cadence is most of it"), §7.3 (rewritten), §6.2, §7.1, §1, §8, abstract, §7.6/§7.7;
  thesis rewritten as a three-part decomposition (grounding 10.5, cadence 7.5, remainder 5, rendering 0).
- 22 Sep 14:00: cadence r2 folded in (two-repeat mean ± sd everywhere); all planned experiments complete; GPU free.
- 22 Sep 16:30 **legibility, style rules and full read-through**: all manuscript figures are now drawn at print width
  (`make_print_figures.py` for Figs. 1, 2, 3, 6; `PRINT=1` in `make_prelim_figures.py`, `make_fig_matching.py` and
  `make_result_figures.py` for the supplement), so every placed figure has scale ≥ 0.94 instead of 0.23–0.70; Table III groups
  repeats into one column (scale 0.86), Table S3 lost two columns (0.96) and the collision table moved to the supplement.
  `docs/paper/PAPER_STYLE_RULES.md` (17 rules) + `docs/paper/latex/check_paper.py` (13 automated checks, main paper and
  supplement) now guard this. A number-by-number cross-check against the generated tables corrected seven claims
  (see `SETUP_NOTES.md`, 22 Sep 16:30) and two cross-reference defects; the per-scene Spearman ρ is now generated into
  `numbers.json` instead of living only in the prose.
- **29 Sep 2026: condensed to 8 pages (done)** — see SETUP_NOTES 29 Sep evening: number audit, logic fixes, figures redrawn, headline table + decomposition figure (`make_headline.py`), per-repeat table and five figures moved to the supplement. The paragraph below is the pre-review plan, kept for the record.
- *Previously planned:* condense to 8 pages. The main paper is 11 pages (overflow ≈ 0.7 of a column). Candidates, in the order I would cut:
  merge §6.6 (collision model) into §6.4 and keep only the body-radius sentence; move Fig. 5 (repeatability) to the supplement
  and keep the two numbers in §6.5; cut §7.5 (sim-to-real implications) to three sentences; shorten §2.1/§2.4 by a third;
  drop the per-category sentence list in §6.3 in favour of Table S1.
- Still to do: author list, acknowledgements; internal
  review pass; artifact release per `docs/paper/ARTIFACT_RELEASE.md`.
- Keep a "what changed and why" appendix from `SETUP_NOTES.md`: each infrastructure fault as a one-line lesson.
- Artifact release: converter, HabitatBot, bridge/evaluator/analysis scripts, Docker recipe, subset definition and per-episode
  records (never HM3D meshes). GPL-3.0 boundary: ApexNav patches (watchdog, server threading, lock dirs) released as a patch set.

## Extension (5–6 Oct 2026): more agents, a wheeled body

Experiments (queues `gazebo_track/scripts/queues/*.txt`, all one observation per action, 3 Gazebo repeats per condition):
- **VLFM** (ICRA 2024): Habitat through the Habitat ROS server (`vlfm_hab_r1`) + Gazebo C2-ps ×3 (`vlfm_c2s_subset200_r*`).
- **ASCENT** (2025, LLM-driven multi-floor): same matrix after the queues free the GPU (Qwen 4-bit; gate passed 6 Oct).
- **PIRLNav**: dropped — released checkpoints are gone (S3 404, upstream issue #11). Say so in §5 (one sentence).
- **ApexNav**: Habitat-server run (`hab_apexnav_srv_r1`, checks the ROS front end against native C0) + third C2-ps repeat.
- **TurtleBot 4 + camera mast (C4-ps)** ×3 vs cylinder C2-ps ×3; split by `analysis/path_steps.py` (27/200 episodes have a shortest
  path a non-climbing robot cannot drive).

Paper changes (stay at 8 pages; `make_agents.py` → T13/T14 → `build_tex.py`):
1. New main-paper Table "Transfer across agents" (T13) and a short "Wheeled body" result (T14 rows: all / drivable / blocked).
2. §5: agents paragraph (VLFM, ASCENT; wrappers keep each policy's own config; ASCENT's 4-bit LLM; PIRLNav unavailable).
3. §6: two subsections — does the decomposition hold for other agents (ΔSR per agent, FP stops, wedges); what a real wheeled body
   adds (tip-overs, climb/cliff blocks, infeasible share).
4. Finding to report with C4: Habitat's default navmesh (cell height 0.2 m, rebuilt by habitat-lab at evaluation) floats a median
   8.4 cm (2–18 cm) above the scanned floor, so Habitat's camera is that much higher than a physical robot's
   (`logs/gz/navmesh_floor_offset.json`). Not a confound for C0 vs C2 (the cylinder rides the same navmesh).
5. Limitations: drop "one agent family" and "the body hovers"; add "4-bit LLM for ASCENT", "TurtleBot cannot climb (13.5 % of
   episodes have no drivable shortest path)". Abstract / intro / contributions / conclusion updated last.
6. Cuts to stay at 8 pages: move Table III per-repeat detail and the C3 row discussion to the supplement if needed.
7. Limitation to add (6 Oct): in the published cylinder model the mast top is cut by the camera's near-clip plane when ApexNav looks
   down (1.9 % of the image, depth 0.05–0.1 m, mapped). Ablation `c2s_mastback_r1` (queues/ablation.txt) measures it; one sentence
   + the number. The TurtleBot condition is free of it (mast behind the lens; tested with `scripts/tb4_camtest.py`).
8. **Front-end finding (6 Oct, central):** ApexNav through the Habitat ROS server = 69.0 % vs native C0 76.5 % (−7.5 pp, p = 0.011):
   two front-end differences of the ROS perception node every Gazebo condition uses: a fixed 0.5 detection threshold instead of
   the per-category LLM threshold (causal test: +2.0 pp, n.s.), and asynchronous release of the planner on the first perception
   message (30–47 % of steps without one of the two results). Both fixed: ROS-routed ApexNav 73.0 vs native 76.5 (n.s.). With the same front end, Gazebo C2-ps is
   +2.5/+6.0 pp vs Habitat (n.s.) — physics+rendering ≈ 0 once executor and cadence match. The decomposition steps (Gazebo vs
   Gazebo) are unaffected; the "remainder" becomes "front end". Causal check `hab_apexnav_srv_llmthr_r1` (threshold switch on).
   Paper: one row each in the headline table (Habitat via ROS front end; + LLM threshold), §6 paragraph, abstract sentence,
   recommendation 7: "evaluate the deployment front end in the source simulator too".

**Status 9 Oct 2026 (paper updated, 8 pages, check_paper PASS; Overleaf `overleaf_does_it_survive_physics_2026-10-09(.zip)`, PDFs
`DRAFT_*_2026-10-09.pdf`, pre-edit backup `backup_2026-10-09_pre_extension/`):** items 1–5, 7, 8 done. Main paper: Table III =
compact T13c (agents + TurtleBot; `make_agents.py`), full T13/T14 → supplement S11/S12; headline table + Fig. 2 gain the H-ROS rows
(`make_headline.py`: `hros`, `hsync`); C2-ps now three repeats (72.7 ± 2.0; cadence +8.7 [4.2, 13.0]; remainder −3.8 [−8.7, 1.3]);
new §6.7; §7.1–7.3, abstract, intro, conclusion rewritten; refs `ascent`, `pirlnav` added. Cuts to stay at 8 pages: §6.1, §6.3
category list, §6.4 ITM/exposure detail, §6.6 timing/ablation numbers, §4.1 wall-test detail, §3.3 record sentence.
**Open:** ASCENT row (Habitat run + r2/r3 pending; text says "pending" — update §6.7, intro/abstract if it changes the story, T13c);
Fig. 1 still shows only the cylinder; html reading page not updated.

**Status 11 Oct 2026:** ASCENT complete — Habitat server 68.0 %, Gazebo C2-ps 65.0 / 68.5 / 69.0 (67.5 ± 2.2), ΔSR −0.5 [−6.8, 5.8],
McNemar p ≥ 0.48; blocked 21/ep in Habitat vs 5–7 for the other agents (its own behaviour). Written into T13c, §6.7, intro, abstract,
conclusion; 8 pages, check PASS; Overleaf `overleaf_does_it_survive_physics_2026-10-11(.zip)`, PDFs `DRAFT_*_2026-10-11.pdf`.
Remaining: author list, acknowledgements, html reading page. Fig. 1 redrawn 11 Oct (both bodies with chase-camera thumbnails, H-ROS box, three agents; caption shortened to stay at 8 pages).

## Restructure (9–11 Nov 2026)

A review of 9 Nov (15 remarks) asked for a background-first abstract, related work merged into the Introduction with the
contributions last, two background sections, benchmark construction inside Experiments, no code text, fewer numbers and more
figures and interpretation. The thesis and claims of §1 are unchanged; the only correction is the real-time factor in the parity
table (App. B; `SETUP_NOTES.md`, 2026-11-11). Order and register are enforced by section E of `PAPER_STYLE_RULES.md`
(`latex/check_prose.py`, run by `check_paper.py` and by the project hooks).

| Sec. | Master heading | Content |
|---|---|---|
| — | Abstract | State of research first; the transfer question; benchmark; findings in words (≤ 4 numbers); release line |
| I | Introduction | ObjectNav → Habitat, HM3D and the protocol → classic methods → semantic and VLM methods → no physics evaluation on matched episodes → our methodology (Fig. 1) → contributions (i)–(iii) and roadmap |
| II | Simulation Environments | A Habitat-Sim, habitat-lab, HM3D; B ROS 2 and Gazebo Harmonic; C differences (Table I) |
| III | State-of-the-Art Navigation Models | A common modular architecture (Fig. 2); B ApexNav; C VLFM; D ASCENT; E shared perception models |
| IV | Executing Discrete Actions on a Physical Body | A three executors (Fig. 3); B what remains physical |
| V | Experiments | A conditions; B scenes, robots, episodes; C protocol and metric parity; D validity, repeats, statistics; E agents and implementation |
| VI | Results and Analysis | A reference scene; B decomposition (Table II, Fig. 4); C anatomy of the residual (Fig. 5); D rendering; E cadence; F front end; G pose, collision, variance; H other agents and the wheeled body (Fig. 6) |
| VII | Discussion | A what transfers; B recommendations; C limitations |
| VIII | Conclusion | Findings in words |
| App. A–C | Supplement | A infrastructure faults; B the two simulators in full and the parity checklist; C additional results (C.1–C.10, including the procedure moved out of Sec. V) |

**Floats.** Main text (6 figures, 2 tables; source names in brackets): Fig. 1 overview [fig1, one column], Fig. 2 architecture
[fig14], Fig. 3 executor [fig3, one column], Fig. 4 decomposition [fig13], Fig. 5 outcome classes [fig15], Fig. 6 agent transfer
[fig17]; Table I simulators, six aspects [T16]; Table II frozen subset [T3]. Supplement (numbered by position, `SUPP_FIGS` /
`SUPP_TABS` in `build_tex.py`): Figs. S1 matching [fig2], S2 scene-00861 outcomes [fig4], S3 per scene [fig12], S4 renderer
[fig8], S5 episode 00829/22 [fig16], S6 repeatability [fig7], S7 agreement [fig6], S8 outcome taxonomy [fig9], S9 distance at
false-positive stops [fig18], S10 stop gallery [fig19], S11 per category [fig5], S12 collision [fig10], S13 timing [fig11], S14
TurtleBot step episodes [fig20]; Tables S1 simulators in full [T17], S2 parity checklist [T1], S3 infrastructure faults [T10],
S4 scene 00861 [T2], S5 outcome classes [T5], S6 per category [T4], S7 renderer per scene [T8], S8 pose source [T7], S9
collision [T6], S10 repeatability [T9], S11 other agents and wheeled body [T13], S12 agents in full [T14], S13 wheeled body in
full [T15], S14 every repeat [T11], S15 gap composition [T12].

**Status 11 Nov 2026:** 8 pages with 0.32 column spare (0.19 with a four-author block), supplement 13 pages, `make_paper.sh`
PASS; PDFs `DRAFT_*_2026-11-11.pdf`, Overleaf `overleaf_does_it_survive_physics_2026-11-11(.zip)`. Remaining: author list,
acknowledgements, a final read.
