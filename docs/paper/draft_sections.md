# Manuscript master (29 Sep 2026 review: numbers re-verified against the raw records, decomposition restated with paired CIs, condensed toward RA-L's 8 pages)

Conventions: citations as `[key]` placeholders; "Fig. N" / "Table N" are figure/table keys that `latex/build_tex.py` renumbers
(main-paper floats: Figs. 1, 3, 13, 8 and Tables 3, 5; everything else is cited by its supplement S-number). Companion:
`PAPER_PLAN.md` (tables/figures), `SETUP_NOTES.md` (evidence trail), `tables/T3c_headline.md` (headline numbers and CIs).

## 1. Introduction

Object-goal navigation (ObjectNav) places an agent in an unseen house and asks it to reach an instance of a named category from
egocentric RGB-D and pose `[objectnav-revisited]`. The strongest zero-shot results on HM3D now come from modular agents that pair
frozen vision–language models (VLMs) with a frontier or value-map exploration policy — VLFM `[vlfm]`, ApexNav `[apexnav]`, WMNav
`[wmnav]`, InstructNav `[instructnav]`, UniGoal `[unigoal]`, AECNav `[aecnav]`, SysNav `[sysnav]`. All of their benchmark numbers were
produced in Habitat `[habitat]`, a *kinematic* simulator: the agent is a cylinder that teleports 0.25 m along a navmesh, turns by
exactly 30°, reads noiseless pose, and is never touched by physics. The field knows that this abstraction leaks. Wall sliding alone
made simulated PointNav rankings nearly uninformative of real-robot rankings `[kadian2020]`; end-to-end ObjectNav policies fell from
77 % to 23 % success on a real robot while modular ones held `[gervet2023]`; and the authors of VLMnav report a "drastic decrease"
when sliding is disabled `[vlmnav]`. What has not been measured is what a VLM-guided ObjectNav agent does when its discrete actions
are executed by a body with a collision volume, a controller and a real-time perception loop, on the same episodes and with the
same metrics as its Habitat evaluation.

We measure this with a *sim-to-sim* transfer study. ApexNav `[apexnav]`, an open state-of-the-art zero-shot agent, is moved from
Habitat into Gazebo Harmonic `[gazebo]` and ROS 2 `[ros2]` without changing its planner. The same HM3D v0.2 scenes are converted
into Gazebo worlds, the same episodes are replayed with identical start poses, goal view points and geodesic reference lengths,
and the ROS topic contract that ApexNav uses in its own Habitat evaluation is served by a Gazebo bridge (Fig. 1). We then
decompose the difference with paired, repeated measurements on a frozen 200-episode subset that spans all 36 validation scenes.

The gap of a naive port is 23.0 success-rate (SR) points (53.5 % against Habitat's 76.5 %), and it has three parts (Fig. 13). The
first is the *executor*, the rule that decides what a discrete `MOVE_FORWARD` means when a body meets a wall. Aborting the move on
contact turns a grazing contact into a permanent wedge; an executor that implements Habitat's own semantics — a blocked move changes
nothing, and the body follows the navmesh floor height — recovers 10.5 points (39.3 on a reference scene). The second is
*perception cadence*: the physical loop feeds the perception stack about five camera frames per action where Habitat's evaluation
feeds one, and restoring one observation per action recovers another 9.3 points. The third, 3.3 points, is not significant. Rendering
is not among them: equalising exposure and rendering Gazebo's frames with Habitat's own renderer both leave the result unchanged,
although the two renderers yield different detector labels at identical poses. Estimated pose costs a further 12.5 points.

Our contributions are: **(i)** an open Habitat→Gazebo transfer benchmark for ObjectNav — an HM3D scene converter, a Habitat-equivalent
robot, an evaluator whose geodesic success and SPL match habitat-lab's, pre-registered validity rules and a lockstep runner — in which
ApexNav's planner runs unmodified in both simulators; **(ii)** a causal decomposition of the transfer gap into executor semantics,
perception cadence, rendering, collision model, pose source and run-to-run variance, with paired statistics over repeats; and **(iii)**
a methodology for physics-grounded evaluation of VLM navigators: an explicit executor contract, stated perception cadence, mandatory
repeats with agreement matrices, and episode-level validity rules.

## 2. Related work

### 2.1 ObjectNav protocol and zero-shot VLM agents
ObjectNav was standardised with six categories, a STOP action, success within a distance of a goal view point, SPL `[spl]` and
Soft-SPL `[softspl]` `[objectnav-revisited]`, on Matterport3D and HM3D `[hm3d]` scenes with semantic annotations `[hm3dsem]`; the same
agent scores differently on HM3D v0.1 and v0.2 `[habitat-lab-2146]`, and protocols differ in action spaces and success radii
`[wmnav, vlmnav]`. We therefore adopt ApexNav's protocol verbatim and reproduce its Habitat numbers on our episodes. Zero-shot agents
follow the modular recipe of ESC `[esc]`, L3MVN `[l3mvn]` and VLFM `[vlfm]` — a frontier map plus a language-grounded score of where
the target is likely to be — and differ mainly in the map and its fusion rule `[wmnav, gamap, apexnav, aecnav, sgnav, unigoal, sysnav]`.
Their dominant failure mode is the false-positive stop, which ApexNav, AECNav and TriHelper counter with re-verification heuristics
`[apexnav, aecnav, trihelper]`. Real-robot evidence is qualitative or small (6 to 190 trials `[vlfm, apexnav, aecnav, sysnav]`), and
none of these agents has been evaluated under physics on Habitat-matched episodes.

### 2.2 Sim-to-real and the kinematic abstraction
Kadian et al. introduced the sim-to-real correlation coefficient and found that disabling wall sliding raised it from 0.18 to 0.84 for
PointNav `[kadian2020]`; simulator shortcuts also change what end-to-end ImageNav policies learn `[monaci2025imagenav]`. Gervet et al.
report ObjectNav sim-to-real correlations of 0.2 that rose to 0.6–0.7 once depth noise and navmesh mismatches were fixed
`[gervet2023]`, and large ImageNav studies report high predictivity `[silwal2023]`. Later work reports demonstrations rather than
paired measurements `[homerobot, navdp]`; whether a physics simulator sits closer to the robot than Habitat has not been asked.

### 2.3 ObjectNav in ROS and Gazebo, and evaluation methodology
ROS-X-Habitat `[rosxhabitat]` is the closest precedent: enabling physics inside Habitat lowered SPL from 0.495 to 0.455 and added 129
stuck episodes of 1008, and its authors judged importing Matterport scenes into Gazebo "not practical". Gazebo VLM-navigation systems
are demonstrations or are evaluated in Habitat `[seek]`; a 900-trial TurtleBot4 study in Gazebo uses named locations and reports no SPL
`[sensors2026]`, and Gazebo has been found to over-estimate perception accuracy relative to a ray-traced simulator `[robocup-gz-isaac]`.
We know of no HM3D, Gibson or ProcTHOR scene previously run in Gazebo. Confidence intervals and repeats are rarely reported for VLM
navigators (exceptions: `[fastslow, goat]`) and latency almost never `[rtnav]`; we treat repeats, exact paired tests `[mcnemar]` and
pre-registered validity rules as part of the protocol.

## 3. Benchmark construction

### 3.1 Design and conditions
Two simulators should disagree only where a physical world would disagree with a kinematic abstraction. We therefore hold fixed
everything that is a choice of the *agent* — scenes, episodes, action vocabulary and step sizes, camera model, success rule and path
reference, planner and perception models — and let the *world* change: Habitat moves a point agent on a navmesh, Gazebo simulates a
body with a collision volume whose actions a controller executes over time. Table 1 in the supplement lists every item.

**Conditions.** **C0** is Habitat with ApexNav's own evaluation (`allow_sliding=false`, as published); **C1** is Habitat with wall
sliding on (reference scene only). **C2** is Gazebo with the final executor of §4 and ground-truth pose, the main physics condition;
**C3** is C2 with pose estimated by slam_toolbox `[slamtoolbox]` from a 2-D lidar. Four variants of C2 change one thing each: the
*contact-abort* executor (§4); the *exposure-matched* bridge, which multiplies every RGB frame by the measured renderer gain; **C2-hr**,
in which the RGB frames are rendered by Habitat-Sim at the robot's pose; and **C2-ps**, which releases exactly one observation per
executed action. **R** compares the two renderers at identical poses without navigation, and a collision-model ablation varies mesh
resolution, body radius and clearance within C2.

### 3.2 Scenes, robot and episodes
The 36 HM3D v0.2 validation scenes `[hm3d]` are converted into static Gazebo Harmonic models. We use the uncompressed GLB release
(Basis-compressed textures break mesh import), map it to the ROS frame by a fixed rotation, keep the full-resolution textured mesh as
the visual and render it unlit with an ambient light, because the scans' lighting is baked into the textures. The collision geometry is
the triangle mesh itself (convex decomposition of whole houses times out), decimated to ≈200 k faces (37 k on scene 00861; full
resolution 268–464 k), and simulated with the bullet-featherstone engine, since DART crashes on these meshes. The robot, HabitatBot,
is Habitat's agent with a collision volume: one rigid upright cylinder of radius 0.18 m spanning 0.10–0.88 m, a camera at 0.88 m with
79° horizontal field of view at 640×480 and a ±30° tilt joint, a contact sensor, and a lidar used only by C3. The world has no gravity;
Gazebo's velocity controller drives the body and holds it at the navmesh floor height (§4). Episodes are the ObjectNav v2 episodes
`[hm3d-objectnav]`; we freeze a stratified 200-episode subset (3–8 per scene, 33–34 per category) with identical start poses, goal view
points and geodesic reference lengths in both simulators (Fig. 2). The geodesic navmesh is recomputed with the agent parameters (radius
0.18 m, height 0.88 m, maximum climb 0.2 m) and matches habitat-lab's `distance_to_goal` on 28 of 28 checked episodes.

### 3.3 Protocol nodes and metric parity
ApexNav's ROS 2 planner consumes RGB, depth, odometry and sensor-pose topics under `/habitat/` plus detection and
image–text-matching messages, and publishes discrete actions. In C0 these come from ApexNav's own Habitat evaluation script, which renders one observation per step
and queries the perception servers once for it. In Gazebo, a bridge node republishes the simulated sensors in Habitat's conventions
(depth normalised to 0–5 m, episode-relative pose, Habitat's camera orientation), and ApexNav's own ROS perception node from its
real-robot release queries the same servers for every frame it receives. An evaluator node replaces habitat-lab's step loop: it
executes each action with the executor of §4, waits for the perception result of the post-action frame (15 s cap), applies ApexNav's
success rule (STOP within 0.2 m geodesic of a goal view point; habitat-lab's default is 0.1 m) and computes SPL and Soft-SPL from the
stored geodesic length. The bridge publishes at 4 Hz while the body moves, so in C2 the perception stack processes about five frames
per action (median 4.9 per scene) — the cadence difference that C2-ps removes. Per-episode records store every action with its
execution, perception and planning times, contacts, blocked moves and infrastructure counters.

### 3.4 Validity, repeats and statistics
A physics-and-network loop has failure modes that a kinematic loop lacks: frozen sensor streams, perception stalls, planner deadlocks.
We detect them per episode from recorded counters (distinct RGB frames per step; steps that waited the full perception timeout after a
warm-up grace; a planner that never acts), quarantine the record and rerun the episode. The rules were fixed during development on
scene 00861, where 18 records were quarantined and rerun; none of the eleven 200-episode Gazebo runs reported here lost a record
(Table 10 in the supplement). Because the planner runs on real-time timers, identical episodes diverge between runs. C2 and the exposure-matched
condition are therefore run three times and C2-ps twice; the remaining conditions are run once and compared with every C2 repeat, so a
single run is never read without the spread of the baseline. All comparisons are paired on identical episodes: exact McNemar tests on
success (with discordant counts), Wilcoxon signed-rank tests on SPL, and 95 % bootstrap confidence intervals (2 000 resamples) for
means and for paired differences, computed on per-episode success averaged over a condition's repeats.

## 4. Executor semantics

### 4.1 Three executors
Habitat's `MOVE_FORWARD` is a 0.25 m teleport on the navmesh; with `allow_sliding=false` a step that would leave the navmesh does not
move the agent at all. A physical body has no navmesh, so the controller must decide what "blocked" means.

*Contact-abort*, the natural first implementation, drives at 0.5 m/s and aborts the move when the contact sensor fires. On scene 00861
it reaches 53.6 % against Habitat's 85.7 % (28 episodes), and 9 of its 13 failures are *wedges* (episodes with ≥ 10 blocked forwards):
after one grazing contact the body rests 1–2 cm from a wall, the sensor keeps firing, and every later forward in every heading is
vetoed (Fig. 3a). Nothing in the geometry prevents motion — teleporting the robot to the same pose gives no contact and a free drive.

*Progress* blocking aborts only when a contact coincides with no forward progress (< 5 mm in 0.15 s). This removes the veto, but in an
early wall test the zero-gravity body pressed against a wall pitched and rode up (76° and +0.55 m after 18 pushes) and climbed onto a
toilet bowl. An attitude and height hold removed both (pitch ≤ 3.5° and height within 1.2 cm in the same test).

The *final contract* is: (i) progress-based blocking; (ii) a blocked move returns the body to its pre-action position and yaw, so a
forward either completes its 0.25 m or changes nothing, as in Habitat; (iii) roll, pitch and height are held by velocity control; and
(iv) the height reference follows the navmesh floor under the body and 0.25/0.45 m ahead of it, so raised floors and stairs are
traversed as in Habitat (Fig. 3c). Without (iv), 10 cm raised bathroom floors block the robot (27–41 blocked forwards on three
episodes of two scenes; 0–1 with floor following, Fig. 3b). A repeat of the wall test with today's body and controller but without the hold
and without the return to pose shows no ride-up (≤ 1.2° pitch, no rise over 20 pushes); we did not isolate what removed it and keep
(iii) as a safeguard.
Under this contract the 28 reference episodes reach 92.9 % in two repeats with 0.4 contacts per episode.

### 4.2 What remains physical
The final executor still differs from Habitat in measurable ways. A blocked forward is an out-and-back excursion that the 4 Hz stream
observes; grazing contacts along walls are allowed and recorded (4.2 per episode on the subset, mostly in bathrooms and narrow
passages); and the collision volume is a 0.18 m cylinder against the scan mesh, whereas Habitat confines a point to a navmesh eroded by
the radius plus one 0.05 m cell. Nine per cent of subset episodes still wedge. We propose (i)–(iv) as the default contract for
discrete-action VLM navigators on physical or physically simulated platforms and release the implementation.

## 5. Experimental setup

The agent is ApexNav `[apexnav]`: a zero-shot modular navigator that fuses open-vocabulary detections into a target-centric semantic map
and selects frontiers adaptively. We use the authors' public ROS 2 release with the planner unmodified; the only changes are
infrastructure patches (a handshake watchdog in the Habitat script, single-threaded perception servers, per-slot lock directories;
Table 10) that do not alter decisions. Perception — GroundingDINO `[groundingdino]` for open-vocabulary detection, YOLOv7 `[yolov7]` for
closed-set classes, MobileSAM `[mobilesam]` for masks and BLIP-2 `[blip2]` image–text matching (ITM) for verification — runs as services
shared by all conditions. Language-model priors are pre-computed for the six categories, so no language model is queried during
navigation. The protocol is ApexNav's: 500 steps, 0.25 m forward steps, 30° turns and 30° tilt steps. Two simulator instances run in
lockstep on one machine (RTX 4090 24 GB, 32 cores); a 200-episode repeat takes ≈10 h in Gazebo and 2.5 h in Habitat, including
per-scene start-up. Habitat C0 is itself run twice, because the planner is the same real-time ROS process in both worlds.

## 6. Results

### 6.1 The reference scene
On scene 00861 (28 episodes) Habitat C0 reaches 85.7 % SR and 44.4 SPL; turning sliding on (C1) lowers this to 75.0 / 36.1 (McNemar
p = 0.45; Wilcoxon on SPL p = 0.048), the direction reported for other agents. The contact-abort executor reaches 53.6 / 29.8 (p = 0.022;
11 Habitat-only against 2 Gazebo-only successes), with nine wedges and six planner "stuck" verdicts. The final executor reaches 92.9 /
45.6 and, in a repeat, 92.9 / 51.0 (p = 0.69 against C0), with 0.1 blocked forwards per episode and no wedges; the two repeats agree
on 24 of 28 outcomes (Table 2 and Fig. 4 in the supplement). On this scene the executor is the whole story — but the scene is not
representative.

### 6.2 The frozen subset: decomposition of the gap
Table 3 and Fig. 13 give the headline. Habitat C0 reaches 76.5 % [70.5, 82.5] and SPL 39.4; its own repeat differs by −2.0 points
(94.0 % agreement). Gazebo C2 reaches 64.0 ± 1.0 % and SPL 32.8 ± 1.6 over three repeats: a deficit of 12.5 points (paired 95 % CI
[−17.7, −7.3]) that is significant in every repeat (McNemar p < 0.001; 32–38 Habitat-only against 9–11 Gazebo-only successes), and
the SPL deficit is significant as well (Wilcoxon p ≤ 0.044). The contact-abort executor, a naive port, is 23.0 points below Habitat
(53.5 %; 54 of 200 episodes wedge), so the executor contract recovers 10.5 of the 23.0 points [5.0, 15.8] and cuts wedged episodes
from 27 % to 9 %. The single-scene picture was misleading: 00861 is one of five scenes on which Gazebo beats Habitat.

The residual of 12.5 points is not rendering: the exposure-matched bridge changes C2 by +1.2 points [−2.7, 4.8] and the Habitat
renderer by −1.5 [−7.5, 4.2] (§6.4). It is mostly perception cadence: one observation per action (C2-ps) reaches 73.3 ± 2.5 % over
two repeats, 9.3 points [4.4, 13.9] above C2, and each C2-ps repeat beats each C2 repeat on identical episodes (27–38 wins against
10–16 losses; McNemar p ≤ 0.066 in all six pairings and ≤ 0.032 in five). The remaining 3.3 points to Habitat are not significant
(p = 0.13 and 0.76; agreement 82.0 and 79.5 %), but the confidence interval, [−8.5, 2.0], does not exclude a difference of several
points. Estimated pose (C3) costs a further 12.5 points [−19.7, −5.7] on top of C2. The decomposition is sequential — each step is
measured with the preceding changes in place — so the parts add up by construction but could interact.

### 6.3 Anatomy of the residual
Table 5 lists the outcome classes. Relative to Habitat's 47 failures, C2 adds 25 per repeat: false-positive stops rise from 24 to
43–48 episodes (+10.7 of the 12.5 points), the planner's own "stuck" verdict from 4 to 12–15 (+4.7), the step budget is exhausted about
as often (11 against 11–16), and "no frontier left" disappears (7 → 0, −3.5). The excess is mostly contact-free. Of the 70–74 C2
failures per repeat, 15–18 are wedges (half or more of them "stuck"), 6–12 have some blocking, and 43–49 have none; 51–61 % have no contact at all,
and 31–37 of the false-positive stops occur without a single blocked forward. Among the 30 episodes that Habitat solves and C2 fails in
at least two of three repeats, 16 end in a false-positive stop in every failing repeat and 7 involve a wedge; 7 episodes go the other
way. The agent reaches a place, believes it sees the target, and stops.

The gap is broad rather than concentrated. Every category loses (bed 88 → 78 %, chair 82 → 68, plant 52 → 44, sofa 82 → 69, toilet
85 → 66, tv_monitor 70 → 60), and Gazebo is below Habitat on 28 of 36 scenes (by more than 10 points on 20), above on 5 and equal on 3
(Figs. 5 and 12). Scene-level success rates correlate between the simulators with Spearman ρ = 0.61, but this is at Gazebo's own
repeat-to-repeat level (ρ = 0.38–0.58 between C2 repeats; 0.82 between the two Habitat runs): with 3–8 episodes per scene, per-scene
effects are dominated by run-to-run noise.

### 6.4 Rendering is not the cause
At 240 identical poses (20 scenes × 12, condition R; Fig. 8, Table 8) the renderers differ mainly in exposure: Gazebo's unlit render is
darker by a global factor of 1.65, and matching brightness raises SSIM from 0.65 to 0.86. BLIP-2 ITM scores correlate at r = 0.87 raw
and 0.91 matched, with a raw offset of +0.018 in Gazebo's favour that matching reduces to +0.004. YOLOv7 label sets, however, are
identical on only 52 % of poses, and the detector reports more target-class objects in Gazebo's render (45–51 target labels present only
in Gazebo against 20–25 only in Habitat); matching brightness leaves this unchanged (50.8 % identical). Both differences point towards
more false-positive stops, so we tested them causally. Running C2 with the exposure-matched bridge (three repeats) gives 64.0 / 65.0 /
66.5 % (65.2 ± 1.3), 43–45 false-positive stops, 76–80.5 % agreement with the C2 repeats and no paired difference (McNemar p ≥ 0.35).
Replacing Gazebo's pixels altogether by Habitat-Sim renders at the robot's exact pose and tilt (C2-hr, 12 ms per frame) gives 62.5 %,
45 false-positive stops (33 without a blocked forward) and 75.5–76.5 % agreement with the C2 repeats (p ≥ 0.57). With Habitat's own
pixels, the Gazebo agent still stops in front of things Habitat's agent does not: the renderer differences are real but inconsequential
for this agent.

### 6.5 Perception cadence
What rendering tests leave is the loop, and one property of the loop is not physical at all: how often the agent perceives. With the
bridge streaming at 4 Hz, ApexNav's perception node fuses about five detections per action, several from mid-motion viewpoints; in
Habitat it fuses exactly one. Releasing one observation per executed action (C2-ps, everything else as in C2) lowers false-positive
stops from 43–48 to 37–39, planner-stuck verdicts from 12–15 to 2–6, wedged episodes from 18–20 to 10–12 and blocked forwards from
3.6 to 2.1 per episode. C2-ps beats the C2 mean on 26 scenes and loses on 7; toilets rise from 66 to 82 % (Habitat 85), chairs from
68 to 84 (82) and plants from 44 to 58 (52), whereas beds fall further (78 → 72; Habitat 88). The two C2-ps repeats agree on 82.5 % of
episodes, as C2 repeats do. The fewer contacts and stuck verdicts suggest that the effect acts through the planner and not only through
the stop decision: with five detections per action, object evidence accumulates faster, and the agent commits earlier to approaching
candidates, often in cluttered rooms. We did not instrument this mechanism directly.

### 6.6 Pose source, collision model and variance
Replacing ground-truth pose by slam_toolbox (C3) gives 51.5 % and SPL 28.2 (agreement with the C2 repeats 66.5–69.5 %, McNemar
p ≤ 0.006) and doubles contacts (8.6 per episode) and blocked forwards (7.7); 35 episodes wedge, false-positive stops rise to 60 and
toilets fall to 33 % (Table 7). C3 inherits C2's cadence, so its cost is measured on top of it. The collision-model ablation (22
episodes of three scenes, three repeats; Table 6) finds no effect of mesh resolution and clearance (78.8 ± 10.5 % against 77.3 ± 7.9 %),
whereas the navmesh-equivalent radius of 0.23 m costs 12 points (66.7 ± 10.5 %) with four times the contacts. These three scenes show no
transfer gap (Habitat 77.3 %), so the ablation bounds the collision model's effect rather than explaining the gap.

Identical episodes flip outcome between Gazebo repeats: pairwise agreement is 80–81 %, and 71 % of episodes have the same outcome in all
three (98 always solved, 44 never, 58 mixed; Fig. 7, Table 9), with a per-episode SPL spread of 10.6 points. Habitat, driven by the same
real-time planner, agrees with itself on 94.0 % (SPL spread 1.9). About two thirds of Gazebo's flip rate (19 % against 6 %) therefore
comes from the physical loop, yet condition means are stable to about one point (SR sd 1.0 over three repeats). Gazebo takes 272 ± 5 s
per episode against Habitat's 61 s; a forward takes 1.36 s and a turn 1.23 s (median), whereas perception waits (median 0.11 s; cap
reached on 0.05 % of steps) and planning (0.06 s) are short (Fig. 11).

## 7. Discussion

### 7.1 What transfers, and what the gap is made of
The physics simulator did not primarily reveal a physics gap. It revealed a *grounding* gap — how a discrete action is executed by a
body — and a *protocol* gap — how often the agent perceives. Both are invisible in Habitat and both are present on a real robot: any
deployment must implement a blocked-move policy inside its controller, and a ROS perception front end naturally consumes frames at
the camera rate. The cadence result also cuts the other way: a real robot running ApexNav's ROS node sees Gazebo's cadence, not
Habitat's, so for this agent the Habitat protocol may overstate deployed success by several points even before physics and pose error.
Neither choice is wrong; each must be stated. Rendering, the usual first suspect, changed detector outputs measurably and outcomes not
at all, which argues for testing appearance causally before invoking it. Whether Gazebo with the contract predicts real robots better
than Habitat requires real trials on the same episodes.

### 7.2 Recommendations for physics-grounded VLM-navigation results
(1) State the executor contract — blocked-move semantics, height following, attitude hold — and report blocked moves and contacts per
episode; with the contract these are small (0.1 blocked forwards per episode on 00861, 3.6 on the subset) and diagnostic when they are
not. (2) State the perception cadence, in observations per action, and match it to the reference benchmark; here it moved success by
9.3 points. (3) Run at least three repeats, report mean ± sd with per-episode agreement, and never attribute a single episode's outcome
to a condition. (4) Pair episodes across simulators and use exact paired tests with confidence intervals on the paired difference.
(5) Pre-register infrastructure validity rules and report excluded-and-rerun counts. (6) Test rendering causally (exposure matching,
render swap) before invoking it. (7) Evaluate on many scenes: the single-scene result here had the wrong sign.

### 7.3 Limitations
We study one agent family (ApexNav); other VLM navigators may be more or less sensitive to cadence. The headline uses ground-truth
pose, and C3 quantifies one estimator. The body hovers under velocity control rather than rolling on wheels. HM3D scans contain holes
and thin geometry that no collision model resolves faithfully. Planner timing depends on host load, which lockstep scheduling bounds.
With 200 episodes a condition's SR has a confidence interval of about ±6 points, so category- and scene-level effects are indicative;
single-repeat conditions are compared only against the spread of the C2 repeats; the cadence result rests on two repeats. C0 and C2 use
ApexNav's two own perception front ends (evaluation script and ROS node); C2-ps equalises their cadence but not other implementation
details, which, with viewpoint divergence and chance, are candidates for the unattributed 3.3 points. No real robot was run.

## 8. Conclusion
We ran a state-of-the-art zero-shot VLM object navigator unmodified in Habitat and in a physics simulator on identical HM3D episodes and
decomposed the transfer gap with paired, repeated measurements. A naive port loses 23.0 success points. An executor that obeys the
benchmark's blocked-move semantics recovers 10.5; one observation per action instead of about five recovers 9.3; the remaining 3.3 are
not significant; rendering contributes nothing measurable; estimated pose costs a further 12.5. We release the pipeline, the executor
contract and the protocol so that physical evaluations of VLM navigators can be compared with the kinematic numbers they extend.

## Abstract
Every published success rate of a zero-shot vision–language object navigator was measured in a kinematic simulator. We ask what
survives when the same agent, on the same scenes and episodes, must move a body through a physics simulator with a controller and a
real-time perception loop. We build a Habitat-to-Gazebo transfer benchmark for ObjectNav on HM3D — scene converter, a Habitat-equivalent
robot, an evaluator with matching geodesic metrics, validity rules and repeats — and run ApexNav's planner unmodified in both worlds. On
a frozen 200-episode subset over 36 scenes, a naive port loses 23.0 success points. An executor that implements Habitat's blocked-move
semantics and navmesh height following recovers 10.5 of them. Of the remaining 12.5, rendering explains none: matching exposure and
rendering the frames with Habitat's own renderer both leave the result unchanged, although detector labels differ on half the poses.
Perception cadence explains most: the physical loop feeds the perception stack about five frames per action against Habitat's one, and
restoring one observation per action recovers 9.3 points, leaving a difference to Habitat that is not significant. Estimated pose costs a
further 12.5 points, and identical episodes flip outcome in one repeat of five. We argue that executor contracts, stated perception
cadence, repeats and multi-scene evaluation must accompany physics-grounded navigation results, and release the benchmark.

## Appendix A — Infrastructure faults found while building the benchmark (Table 10)

Table 10 lists every infrastructure fault met during development, its root cause, the detector or fix, and the episodes it
touched. The validity rules derived from it were fixed before the subset runs; no subset record was quarantined.

| Fault | Symptom | Root cause | Detector / fix | Episodes affected |
|---|---|---|---|---|
| Frozen RGB with live depth | identical saved frames; planner scores the same image | CycloneDDS best-effort 1.2 MB image subscriptions died silently in the bridge | bridge watchdog (re-subscribe on stale rgb/depth, skew guard); DDS pinned to loopback; validity rule on distinct frames | 3 of 28 (scene 00861, first batch) |
| Planner never acts | INIT forever | same DDS stall on the depth stream | evaluator aborts run (exit 3), orchestrator restarts and resumes | 5 of 28 (recorded as 0-step, discarded) |
| Perception blackouts (2–8 min) | both slots idle, GPU idle | (a) shared client lock files starving one client; (b) non-thread-safe VLM Flask servers under two clients → HTTP 500 → 20–30 s client retries | servers single-threaded; per-slot lock dirs; 15 s sync timeout with per-step counters; validity rule (≥3 stalled steps after warm-up) | 6 + 4 of 28 (00861), then 0 |
| Handshake deadlock (Habitat mode) | planner in WAIT_ACTION_FINISH, evaluation waiting for an action | one lost message on the websocket path; ApexNav's loop has no recovery | 60 s watchdog re-sends ACTION_FINISH | 1 event in 200 episodes |
| Planner memory growth | ≈0.2 GB per episode | maps/clouds not released on episode reset | planners restarted at every scene-pair start | none (prevented) |
| Container-start disturbance | ~2 min perception lag on the other slot | GPU/EGL load + DDS discovery bursts | lockstep scene pairs (both slots start together); reruns absorb the rest | ≤1 per scene pair |
| Startup warm-up | first 4–8 steps wait the full 15 s sync timeout | two perception nodes initialising against shared servers | excluded from the stall rule (10-step grace); recorded | — |

## Appendix B — Benchmark parity checklist (Table 1)

Table 1 lists, item by item, what is held fixed between the two simulators and what differs by construction.

| Item | Habitat (ApexNav C0) | Gazebo (C2) | Held fixed? |
|---|---|---|---|
| Scenes | HM3D v0.2 val, 36 houses | same houses, uncompressed GLB → static model; full-resolution textured visual; decimated triangle-mesh collision (≈200 k faces; 37 k on 00861) | scenes yes; collision geometry is Gazebo-only |
| Episodes | ObjectNav v2 episodes: start pose, goal view points, `geodesic_distance` | identical, transformed to the ROS frame by the fixed Habitat→ROS map `(−z, −x, y)` | yes |
| Actions | `MOVE_FORWARD` 0.25 m, `TURN_LEFT/RIGHT` 30°, `LOOK_UP/DOWN` 30°, `STOP` | same vocabulary; executed by velocity control over time | vocabulary yes; execution differs by construction |
| Blocked move | `allow_sliding=false`: no motion if the step leaves the navmesh | contact + stall → return to the pre-action pose (final contract); contact-abort as ablation | semantics matched (final), execution physical |
| Step budget | 500 | 500 | yes |
| Agent body | cylinder r 0.18 m, h 0.88 m; navmesh eroded by radius + 0.05 m cell | single rigid body r 0.18 m, 0.10–0.88 m, contact sensor; collision against the scan mesh | radius yes; erosion vs mesh contact differs |
| Height | navmesh height (max climb 0.2 m) | height hold at the navmesh floor under the robot and 0.25/0.45 m ahead (§4) | yes (by construction) |
| Camera | 640×480, HFoV 79°, at 0.88 m, tilt ±30° | same intrinsics and pose; Gazebo ogre2 unlit render | geometry yes; renderer differs (condition R) |
| Depth | 0–5 m, normalised `/5` before the planner | same normalisation in the bridge | yes |
| Pose | noiseless GPS + compass, episode-relative | ground-truth model pose (C2) or slam_toolbox (C3), episode-relative | yes for C2; varied in C3 |
| Perception front end | ApexNav's Habitat script queries the perception servers once per step | ApexNav's ROS perception node queries the same servers for every received frame (4 Hz, ≈5 per action); the evaluator waits for the post-action result (15 s cap) | models yes; cadence differs (one per action in C2-ps) |
| Success | STOP within 0.2 m geodesic of a goal view point (ApexNav's setting; habitat-lab default 0.1 m) | same rule; geodesic from habitat-sim's PathFinder on the recomputed navmesh (identical on 28 checked episodes) | yes |
| SPL / Soft-SPL / DTG | habitat-lab | same formulas from the stored geodesic reference | yes |
| Planner | ApexNav ROS 2 planner, authors' public release (version pinned in the artifact) | same binary, same container image | yes |
| Perception servers | GroundingDINO, YOLOv7, MobileSAM, BLIP-2 ITM | same processes, shared | yes |
| Time | simulator-stepped, no wall-clock | real-time planner timers, simulation as fast as compute allows | differs |

## Appendix C — Additional results

### C.1 Full per-repeat table and gap composition
Table 11 lists every repeat of every subset condition with 95 % bootstrap confidence intervals, Soft-SPL, distance to goal and wall
time; Table 12 gives the change of each outcome class relative to Habitat in percentage points, for C2 and C3. Soft-SPL falls less than
SPL (42.4 → 37.6), and the final distance to goal rises from 1.14 to 3.7 m because false-positive stops happen far from the target.
Fig. 6 shows the paired 2×2 outcome tables for the three C2 repeats and the per-episode SPL scatter, and Fig. 9 the outcome classes of
every condition as stacked bars.

### C.2 Per category, per scene and repeatability
Table 4 and Fig. 5 give per-category success for Habitat, C2 and C2-ps; Fig. 12 the per-scene difference for C2 and C3. The deficit
exceeds 25 points on 5 scenes; scene 00861 contributes 6 subset episodes, on which C2 is 11 points above Habitat. The per-scene Spearman
correlation between Habitat and single C2 repeats is 0.40–0.59, between Habitat and the C2-ps mean 0.58, and between C3 and Habitat
0.48. Table 9 and Fig. 7 give the pairwise agreement of the three C2 repeats: of the 153 episodes Habitat solves, 91 are solved in all
three repeats; of the 47 it fails, 7 are solved in all three and none in exactly two.

### C.3 Collision model and timing
The collision ablation (Table 6, Fig. 10) runs the progress executor on the 22 subset episodes of scenes 00815, 00821 and 00861 with
three repeats per variant: the decimated mesh with radius 0.18 m and clearance 0.10 m (baseline, 78.8 ± 10.5 %, 1.2 contacts per
episode), the full-resolution mesh with clearance 0.20 m (77.3 ± 7.9 %, 1.4) and the full-resolution mesh with the navmesh radius
0.23 m (66.7 ± 10.5 %, 4.6 contacts, 2.3 wedged episodes per repeat). Our decimated mesh is slightly more permissive than the
full-resolution one; neither resolves thin scan geometry faithfully. Fig. 11 shows per-action execution times, perception waits and
planner response times for C2 repeat 1 (16 of 34 446 steps reached the 15 s perception cap).

### C.4 Scene and episode matching
Fig. 2 shows scene 00861 at one episode's start floor with its start, goal instances and view points, and three identical poses rendered
by both simulators; Table 8 gives the renderer comparison per scene.
