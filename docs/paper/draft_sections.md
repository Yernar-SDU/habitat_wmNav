# Manuscript master (9 Oct 2026 extension: VLFM and ASCENT, TurtleBot 4 (C4-ps), Habitat ROS server and the front-end finding, third C2-ps repeat; 29 Sep 2026 review before that)

Conventions: citations as `[key]` placeholders; "Fig. N" / "Table N" are figure/table keys that `latex/build_tex.py` renumbers
(main-paper floats: Figs. 1, 3, 13, 8 and Tables 3, 5, 13; everything else is cited by its supplement S-number). Companion:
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
decompose the difference with paired, repeated measurements on a frozen 200-episode subset that spans all 36 validation scenes,
and repeat the central comparison with two further agents, VLFM `[vlfm]` and ASCENT `[ascent]`, and with a wheeled TurtleBot 4.

The gap of a naive port is 23.0 success-rate (SR) points (53.5 % against Habitat's 76.5 %), and it has three parts (Fig. 13). The
first is the *executor*, the rule that decides what a discrete `MOVE_FORWARD` means when a body meets a wall. Aborting the move on
contact turns a grazing contact into a wedge; an executor that implements Habitat's own semantics — a blocked move changes
nothing, and the body follows the navmesh floor height — recovers 10.5 points (39.3 on one reference scene). The second is
*perception cadence*: the physical loop feeds the perception stack about five camera frames per action where Habitat's evaluation
feeds one, and restoring one observation per action recovers another 8.7 points. The third, 3.8 points and not significant, is
consistent with the *deployment front end* rather than physics: the ROS perception path of every Gazebo condition, in which the
planner acts on the first of two asynchronous perception messages, costs 7.5 points inside Habitat itself; with that front end in both
worlds, Gazebo is level with Habitat (+3.7, n.s.). Rendering has no measurable effect: equalising exposure and rendering Gazebo's
frames with Habitat's own renderer change the result by +1.2 and −1.5 points (n.s.). VLFM and ASCENT transfer the same way (+3.5 and −0.5, n.s.). A TurtleBot 4 loses 7.8 points against the
cylinder, about half of it on the 27 episodes whose shortest path has a step it cannot climb, and estimated pose costs 12.5.

Our contributions are: **(i)** an open Habitat→Gazebo transfer benchmark for ObjectNav — an HM3D scene converter, a Habitat-equivalent
robot and a wheeled TurtleBot 4, an evaluator whose geodesic success and SPL match habitat-lab's, a Habitat ROS server that runs the
same agent process in Habitat, pre-registered validity rules and a lockstep runner — in which three zero-shot agents run unmodified
in both simulators; **(ii)** a causal decomposition of the transfer gap into executor semantics, perception cadence, deployment front
end, rendering, collision model, pose source, body and run-to-run variance, with paired statistics over repeats; and **(iii)**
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
ROS-X-Habitat `[rosxhabitat]` is the closest precedent: enabling physics inside Habitat lowered SPL (0.495 → 0.455) and added stuck
episodes, and its authors judged importing Matterport scenes into Gazebo "not practical". Gazebo VLM-navigation systems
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
resolution, body radius and clearance within C2. **C4-ps** is C2-ps with a wheeled TurtleBot 4 under gravity instead of the cylinder.
**H-ROS** serves an agent's own ROS process from habitat-sim, one observation per action, through a *Habitat ROS server* with the
bridge's topic contract, handshake and release rule; it isolates the deployment front end from the world.

### 3.2 Scenes, robot and episodes
The 36 HM3D v0.2 validation scenes `[hm3d]` are converted into static Gazebo Harmonic models. We use the uncompressed GLB release,
keep the full-resolution textured mesh as the visual and render it unlit, because the scans' lighting is baked into the textures. The collision geometry is
the triangle mesh itself (convex decomposition of whole houses times out), decimated to ≈200 k faces (37 k on scene 00861; full
resolution 268–464 k), and simulated with the bullet-featherstone engine (DART's mesh loader crashed on them without vertex normals). The robot, HabitatBot,
is Habitat's agent with a collision volume: one rigid upright cylinder of radius 0.18 m spanning 0.10–0.88 m, a camera at 0.88 m with
79° horizontal field of view at 640×480 and a ±30° tilt joint, a contact sensor, and a lidar used only by C3. The world has no gravity;
Gazebo's velocity controller drives the body and holds it at the navmesh floor height (§4). The TurtleBot 4 of C4-ps is the official
Create 3 base (differential drive, radius 0.17 m; it climbs 1.5 cm) with the same camera at 0.88 m on a mast behind it.
It runs under gravity in DART (bullet-featherstone does not yaw a differential drive) on the full-resolution scan, above a flat net
1.5 cm below the scanned floor that bridges scan holes; footprint and turn guards emulate the Create 3's cliff sensors and refuse a
move over a drop or an open void. Habitat's navmesh floats a median 8.4 cm (2–18 cm per scene) above the scanned floor, so Habitat's
camera, and the cylinder's that follows the navmesh, sits that much higher than a wheeled robot's. Episodes are the ObjectNav v2 episodes
`[hm3d-objectnav]`; we freeze a stratified 200-episode subset (3–8 per scene, 33–34 per category) with identical start poses, goal view
points and geodesic reference lengths in both simulators (Fig. 2). The geodesic navmesh is recomputed with the agent parameters (radius
0.18 m, height 0.88 m, maximum climb 0.2 m) and matches habitat-lab's `distance_to_goal` at reset to the millimetre on all 200 subset episodes.

### 3.3 Protocol nodes and metric parity
ApexNav's ROS 2 planner consumes RGB, depth, odometry and sensor-pose topics under `/habitat/` plus detection and
image–text-matching messages, and publishes discrete actions. In C0 these come from ApexNav's own Habitat evaluation script, which renders one observation per step
and queries the perception servers once for it. In Gazebo, a bridge node republishes the simulated sensors in Habitat's conventions
(depth normalised to 0–5 m, episode-relative pose, Habitat's camera orientation), and ApexNav's own ROS perception node from its
real-robot release queries the same servers for every frame it receives. An evaluator node replaces habitat-lab's step loop: it
executes each action with the executor of §4, releases the planner on the first perception message (detections or ITM score) of the
post-action frame (15 s cap), applies ApexNav's
success rule (STOP within 0.2 m geodesic of a goal view point; habitat-lab's default is 0.1 m) and computes SPL and Soft-SPL from the
stored geodesic length. The bridge publishes at 4 Hz while the body moves, so in C2 the perception stack processes about five frames
per action (median 4.9 per scene) — the cadence difference that C2-ps removes.

### 3.4 Validity, repeats and statistics
A physics-and-network loop has failure modes that a kinematic loop lacks: frozen sensor streams, perception stalls, planner deadlocks.
We detect them per episode from recorded counters (distinct RGB frames per step; steps that waited the full perception timeout after a
warm-up grace; a planner that never acts), quarantine the record and rerun the episode. The rules were fixed during development on
scene 00861, where 18 records were quarantined and rerun; in the 200-episode runs they caught two perception stalls and six TurtleBot
physics faults, all rerun; two corrections of the TurtleBot's cliff guards were applied by rerunning every episode in which a guard
had fired (Table 10 and App. A in the supplement). Because the planner runs on real-time timers, identical episodes diverge between
runs. C2, the exposure-matched condition, C2-ps, C4-ps and the new agents' Gazebo conditions are therefore run three times and C0 twice;
single-run conditions are read against the spread of the repeated ones. All comparisons are paired on identical episodes: exact McNemar tests on
success (with discordant counts), Wilcoxon signed-rank tests on SPL, and 95 % bootstrap confidence intervals (2 000 resamples) for
means and for paired differences, computed on per-episode success averaged over a condition's repeats.

## 4. Executor semantics

### 4.1 Three executors
Habitat's `MOVE_FORWARD` is a 0.25 m teleport on the navmesh; with `allow_sliding=false` a step that would leave the navmesh does not
move the agent at all. A physical body has no navmesh, so the controller must decide what "blocked" means.

*Contact-abort*, the natural first implementation, drives at 0.5 m/s and aborts the move when the contact sensor fires. On scene 00861
it reaches 53.6 % against Habitat's 85.7 % (28 episodes), and 7 of its 13 failures are *wedges* (episodes with ≥ 10 blocked forwards; 9 in all):
after one grazing contact the body rests 1–2 cm from a wall, the sensor keeps firing, and every later forward in every heading is
vetoed (Fig. 3a). Nothing in the geometry prevents motion — teleporting the robot to the same pose gives no contact and a free drive.

*Progress* blocking aborts only when a contact coincides with no forward progress (< 5 mm in 0.15 s). This removes the veto; in an
early wall test the zero-gravity body then pitched and rode up a wall (76° after 18 pushes), which an attitude and height hold prevented.

The *final contract* is: (i) progress-based blocking; (ii) a blocked move returns the body to its pre-action position and yaw, so a
forward either completes its 0.25 m or changes nothing, as in Habitat; (iii) roll, pitch and height are held by velocity control; and
(iv) the height reference follows the navmesh floor under the body and 0.25/0.45 m ahead of it, so raised floors and stairs are
traversed as in Habitat (Fig. 3c). Without (iv), 10 cm raised bathroom floors block the robot (27–41 blocked forwards on three
episodes of two scenes; 0–1 with floor following, Fig. 3b). A repeat of the wall test with the final body shows no ride-up even
without the hold; we keep (iii) as a safeguard.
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
infrastructure patches that do not alter decisions (Table 10). Perception — GroundingDINO `[groundingdino]` for open-vocabulary detection, YOLOv7 `[yolov7]` for
closed-set classes, MobileSAM `[mobilesam]` for masks and BLIP-2 `[blip2]` image–text matching (ITM) for verification — runs as services
shared by all conditions. ApexNav's language-model priors are pre-computed for the six categories, so it queries no language model
during navigation. The protocol is ApexNav's: 500 steps, 0.25 m forward steps, 30° turns and 30° tilt steps. Two simulator instances run in
lockstep on one machine (RTX 4090 24 GB, 24 cores); a 200-episode repeat takes ≈10 h in Gazebo and 2.5 h in Habitat, including
per-scene start-up. Habitat C0 is itself run twice, because the planner is the same real-time ROS process in both worlds.

Two further agents test generality. VLFM `[vlfm]` builds a value map from BLIP-2 ITM scores and approaches detected targets with a
learned PointNav policy; ASCENT `[ascent]` adds a multi-floor map and ranks frontiers with a language model (Qwen2.5-7B, here 4-bit
for memory) and its own detectors (RAM++, D-FINE). Both run from their public code with their own HM3D configurations behind thin ROS
wrappers that read the same topics, and share the perception servers with ApexNav. Each is run once through the Habitat ROS server
and three times in C2-ps. PIRLNav `[pirlnav]` was planned as a learned end-to-end baseline, but its released checkpoints are no longer
downloadable.

## 6. Results

### 6.1 The reference scene
On scene 00861 (28 episodes) Habitat C0 reaches 85.7 % SR and 44.4 SPL; wall sliding (C1) lowers this to 75.0 (McNemar p = 0.45),
the opposite of other agents, because ApexNav's planner assumes that a blocked move does not displace the agent. The contact-abort executor reaches 53.6 (p = 0.022) with nine wedges, the final executor 92.9
in each of two repeats (p = 0.69 against C0) with no wedges (Table 2 and Fig. 4 in the supplement). On this scene the executor is the
whole story — but the scene is not representative.

### 6.2 The frozen subset: decomposition of the gap
Table 3 and Fig. 13 give the headline. Habitat C0 reaches 76.5 % [70.5, 82.5] and SPL 39.4; its own repeat differs by −2.0 points
(94.0 % agreement). Gazebo C2 reaches 64.0 ± 1.0 % and SPL 32.8 ± 1.6 over three repeats: a deficit of 12.5 points (paired 95 % CI
[−17.7, −7.3]) that is significant in every repeat (McNemar p < 0.001), as is the SPL deficit (Wilcoxon p ≤ 0.044). The contact-abort executor, a naive port, is 23.0 points below Habitat
(53.5 %; 54 of 200 episodes wedge), so the executor contract recovers 10.5 of the 23.0 points [5.0, 15.8] and cuts wedged episodes
from 27 % to 9 %. The single-scene picture was misleading: 00861 is one of five scenes on which Gazebo beats Habitat.

The residual of 12.5 points is not rendering: the exposure-matched bridge changes C2 by +1.2 points [−2.7, 4.8] and the Habitat
renderer by −1.5 [−7.5, 4.2] (§6.4). It is mostly perception cadence: one observation per action (C2-ps) reaches 72.7 ± 2.0 % over
three repeats, 8.7 points [4.2, 13.0] above C2, and each C2-ps repeat beats each C2 repeat on identical episodes (27–38 wins against
10–16 losses; McNemar p ≤ 0.073 in all nine pairings and ≤ 0.036 in seven). The remaining 3.8 points to Habitat are not significant
(p = 0.13–0.76; agreement 79.5–82.0 %; CI [−8.7, 1.3]). Estimated pose (C3) costs a further 12.5 points [−19.7, −5.7] on top of C2.
The decomposition is sequential — each step is measured with the preceding changes in place — so the parts add up by construction but
could interact.

*The remainder is consistent with the front end.* C0 uses ApexNav's Habitat evaluation script, which delivers detections and ITM
score together; every Gazebo condition uses the ROS perception node of its real-robot release, whose two results arrive as separate
messages, and the evaluator releases the planner on the first. Run inside Habitat (H-ROS), this front end costs 7.5 points against C0
(69.0 %, [−12.5, −2.5], p = 0.011; false-positive stops 24 → 40); in a three-episode diagnostic 30–47 % of steps were planned without
one of the two results. Waiting for both recovers 5.5 points [1.0, 10.5] (74.5 %; −2.0 against C0, p = 0.59), whereas the node's
per-category instead of fixed detection threshold adds 2.0 alone (n.s.) and nothing on top. With the same front end in both worlds,
Gazebo C2-ps is level with Habitat (+3.7 [−1.7, 9.2]): once executor, cadence and front end match, physics and rendering cost this
agent nothing measurable.

### 6.3 Anatomy of the residual
Table 5 lists the outcome classes. Relative to Habitat's 47 failures, C2 adds 25 per repeat: false-positive stops rise from 24 to
43–48 episodes (+10.7 of the 12.5 points), the planner's own "stuck" verdict from 4 to 12–15 (+4.7), the step budget is exhausted about
as often (11 against 11–16), and "no frontier left" disappears (7 → 0, −3.5). The excess is mostly contact-free: of the episodes Habitat
solves and a C2 repeat fails, 56–64 % have no contact at all, and 31–37 of the false-positive stops occur without a single blocked forward. The agent reaches a place, believes it sees the target, and stops.

The gap is broad rather than concentrated: every category loses (Table 4), Gazebo is below Habitat on 28 of 36 scenes and above on 5
(Fig. 12), and scene-level success correlates between Habitat and single C2 repeats (Spearman ρ = 0.40–0.59)
about as strongly as between C2 repeats (0.38–0.58).

### 6.4 Rendering is not the cause
At 240 identical poses (20 scenes × 12, condition R; Fig. 8, Table 8) the renderers differ mainly in exposure: Gazebo's unlit render is
darker by a global factor of 1.65, and matching brightness raises SSIM from 0.65 to 0.86. BLIP-2 ITM scores correlate at r = 0.87
(0.91 matched). YOLOv7 label sets, however, are
identical on only 52 % of poses, and the detector reports more target-class objects in Gazebo's render (45–51 against 20–25 target labels
present in only one renderer); matching brightness leaves this unchanged. Both differences point towards
more false-positive stops, so we tested them causally. Running C2 with the exposure-matched bridge (three repeats) gives 65.2 ± 1.3 %,
43–45 false-positive stops and no paired difference to C2 (McNemar p ≥ 0.34).
Replacing Gazebo's pixels altogether by Habitat-Sim renders at the robot's exact pose and tilt (C2-hr) gives 62.5 %,
45 false-positive stops and 75.5–76.5 % agreement with the C2 repeats (p ≥ 0.56). With Habitat's own
pixels, the Gazebo agent still stops in front of things Habitat's agent does not: the renderer differences are real but have no measurable effect
for this agent.

### 6.5 Perception cadence
What rendering tests leave is the loop, and one property of the loop is not physical at all: how often the agent perceives. With the
bridge streaming at 4 Hz, ApexNav's perception node fuses about five detections per action, several from mid-motion viewpoints; in
Habitat it fuses exactly one. Releasing one observation per executed action (C2-ps, everything else as in C2) lowers false-positive
stops from 43–48 to 37–39, planner-stuck verdicts from 12–15 to 2–6, wedged episodes from 18–20 to 10–14 and blocked forwards from
3.6 to 2.2 per episode. C2-ps beats the C2 mean on 24 scenes and loses on 5; toilets rise from 66 to 79 % (Habitat 85), chairs from
68 to 83 (82) and plants from 44 to 58 (52), whereas beds fall further (78 → 74; Habitat 88). The C2-ps repeats agree on 79.5–84.0 %
of episodes, as C2 repeats do. The fewer contacts and stuck verdicts suggest that the effect also acts
through the planner, not only through the stop decision.

### 6.6 Pose source, collision model and variance
Replacing ground-truth pose by slam_toolbox (C3) gives 51.5 % and SPL 28.2 (McNemar p ≤ 0.006 against each
C2 repeat) and doubles contacts (8.6 per episode) and blocked forwards (7.7); 35 episodes wedge and false-positive stops rise to 60
(Table 7). C3 inherits C2's cadence, so its cost is measured on top of it. The collision-model ablation (22
episodes of three scenes, three repeats; Table 6) finds no effect of mesh resolution and clearance,
whereas the navmesh-equivalent radius of 0.23 m costs 12 points with four times the contacts. These three scenes show no
transfer gap (Habitat 77.3 %), so the ablation finds no collision-model effect where there is no gap; it cannot rule one out where the gap is.

Identical episodes flip outcome between Gazebo repeats: pairwise agreement is 80–81 %, and 71 % of episodes have the same outcome in all
three (98 always solved, 44 never, 58 mixed; Fig. 7, Table 9), with a per-episode SPL spread of 10.6 points. Habitat, driven by the same
real-time planner, agrees with itself on 94.0 % (SPL spread 1.9). About two thirds of Gazebo's flip rate (19 % against 6 %) therefore
comes from the physical loop, including its asynchronous perception release, yet condition means are stable to one or two points (SR
sd 0.6–2.2 over three repeats). Gazebo takes 272 s
per episode against Habitat's 61 s, almost all of it motion (Fig. 11).

### 6.7 Other agents and a wheeled body
Table 13 repeats the central comparison for two more agents and a wheeled body (full detail in Tables 14 and 15). VLFM, run through the
Habitat ROS server, reaches 63.5 % in Habitat and 67.0 ± 0.9 % in C2-ps (+3.5 [−2.0, 9.2]; McNemar p ≥ 0.26 in each repeat) with
unchanged false-positive stops (28 → 27–29). ASCENT, which consults a language model at frontier decisions, reaches 68.0 % in
Habitat and 67.5 ± 2.2 % in C2-ps (−0.5 [−6.8, 5.8]; McNemar p ≥ 0.48). It is blocked far more often than the other agents in both worlds
(21 blocked moves per episode in Habitat against 5–7; 7 against 2 in Gazebo), so its contacts are its own behaviour, not Gazebo's.
Like ApexNav, neither agent loses anything measurable once executor, cadence and front end match. On the
TurtleBot 4, ApexNav reaches 64.8 ± 0.6 % against 72.7 % on the cylinder (−7.8 [−13.5, −2.2]). On the 27 episodes whose shortest path
contains a rise above 1.5 cm or a drop deeper than 5 cm — thresholds, raised bathroom floors, stairs — it falls to 34.6 % (−30.9); on the
other 173 the difference is −4.2 [−9.2, 1.0], which also contains the TurtleBot's lower camera (§3.2). Episodes with ≥ 10 blocked
or refused forwards double (10–14 → 23–26), but wedges against walls do not (12–15): the extra episodes are held at drops by the
cliff guard, which refuses 524–651 forwards per repeat; 2–5 episodes per repeat end tipped over. The guard-correction reruns may overstate
the TurtleBot's SR by ≈ 1.7 points (App. A). The body also exposes an agent property that a cylinder hides: when a turn is
refused, ApexNav repeats it instead of turning the other way.

## 7. Discussion

### 7.1 What transfers, and what the gap is made of
The physics simulator did not primarily reveal a physics gap. It revealed a *grounding* gap — how a discrete action is executed by a
body — a *protocol* gap — how often the agent perceives — and a *front-end* gap — how the deployed perception node hands its results
to the planner. All three are invisible in Habitat's own evaluation and all are present on a real robot: a deployment must implement
a blocked-move policy in its controller, and a ROS perception node consumes frames at the camera rate while a planner that does not
wait for it acts on partial results. For ApexNav this front end alone is worth 7.5 points in Habitat, so the Habitat protocol overstates deployed success
before physics, body and pose error are added. Neither choice is wrong; each must be stated. Rendering, the usual first suspect,
changed detector outputs but not outcomes, measurably. A real
body adds what the cylinder abstracts away — steps it cannot climb, tip-overs, and refused moves the agent must handle.

### 7.2 Recommendations for physics-grounded VLM-navigation results
(1) State the executor contract — blocked-move semantics, height following, attitude hold — and report blocked moves and contacts per
episode; with the contract these are small (0.1 blocked forwards per episode on 00861, 3.6 on the subset) and diagnostic when they are
not. (2) State the perception cadence, in observations per action, and match it to the reference benchmark; here it moved success by
8.7 points. (3) Run at least three repeats, report mean ± sd with per-episode agreement, and never attribute a single episode's outcome
to a condition. (4) Pair episodes across simulators and use exact paired tests with confidence intervals on the paired difference.
(5) Pre-register infrastructure validity rules and report excluded-and-rerun counts. (6) Test rendering causally (exposure matching,
render swap) before invoking it. (7) Evaluate on many scenes: the single-scene result here had the wrong sign. (8) Evaluate the
deployed perception front end in the source simulator too: here it cost 7.5 points before any physics.

### 7.3 Limitations
We study three zero-shot modular agents and no learned end-to-end policy (PIRLNav's checkpoints are unavailable), and ASCENT runs its
language model 4-bit. The headline uses ground-truth pose, and C3 quantifies one estimator. The cylinder hovers under velocity control;
the TurtleBot cannot climb, so 13.5 % of episodes have no drivable shortest path for it, and its cliff guards act on the scan, whose
holes and thin geometry no collision model resolves faithfully. In the cylinder model the camera's near-clip plane cuts the top of the
mast when ApexNav looks down (1.9 % of the image); a mast behind the lens changes C2-ps by +2.3 points [−2.0, 6.7]. Planner timing
depends on host load, which lockstep scheduling bounds. With 200 episodes a condition's SR has a confidence interval of about ±6
points, so category- and scene-level effects are indicative; single-run conditions, including the front-end runs, are read
against the spread of the repeated ones. No real robot was run.

## 8. Conclusion
We ran zero-shot VLM object navigators unmodified in Habitat and in a physics simulator on identical HM3D episodes and decomposed the
transfer gap with paired, repeated measurements. For ApexNav a naive port loses 23.0 success points. An executor that obeys the
benchmark's blocked-move semantics recovers 10.5; one observation per action instead of about five recovers 8.7; the remaining 3.8 are
consistent with the deployed perception front end, which alone costs 7.5 inside Habitat; rendering contributes nothing measurable; estimated pose costs
a further 12.5. VLFM and ASCENT transfer without measurable loss under the same protocol, and a wheeled TurtleBot 4 loses 7.8 points,
about half of it on steps it cannot climb. We release the pipeline, the executor contract and the protocol so that physical evaluations of VLM navigators can be
compared with the kinematic numbers they extend.

## Abstract
Every published benchmark success rate of a zero-shot vision–language object navigator was measured in a kinematic simulator. We ask what
survives when the same agent, on the same scenes and episodes, must move a body through a physics simulator with a controller and a
real-time perception loop. We build a Habitat-to-Gazebo transfer benchmark for ObjectNav on HM3D — scene converter, a Habitat-equivalent
robot and a wheeled TurtleBot 4, matching metrics, a Habitat ROS server, validity rules and repeats — and run
agents unmodified in both worlds. On a frozen 200-episode subset over 36 scenes, a naive port of ApexNav loses 23.0 success points. An
executor that implements Habitat's blocked-move semantics and navmesh height following recovers 10.5 of them. Of the remaining 12.5,
rendering has no measurable effect: matching exposure and rendering the frames with Habitat's own renderer change it by under two points.
Perception cadence explains most: restoring Habitat's one observation per action, against about five, recovers 8.7 points. The last
3.8 are consistent with the deployed perception front end, which alone costs 7.5 points when run inside Habitat; with the same front
end in both worlds the difference vanishes, and VLFM and ASCENT transfer without measurable loss as well. A wheeled body costs 7.8
points, about half of it on episodes with steps it cannot climb; estimated pose costs 12.5, and identical episodes change outcome
between repeats about one time in five. We argue that executor contracts, stated
perception cadence and front end, repeats and multi-scene evaluation must accompany physics-grounded navigation results, and release
the benchmark.

## Appendix A — Infrastructure faults found while building the benchmark (Table 10)

Table 10 lists every infrastructure fault met during development, its root cause, the detector or fix, and the episodes it
touched. The validity rules derived from it were fixed before the subset runs; in those runs they quarantined and reran two records
for perception stalls (the contact-abort run and one Habitat ROS server run) and six TurtleBot records for physics faults. Separately,
two corrections of the TurtleBot's cliff guards (a turn guard after a fall down a stair edge; ignoring unscanned slits narrower than
8 cm, which had boxed the robot in) were applied by rerunning every episode in which a guard had fired (26 and 121 records). Episodes
without a guard event replay unchanged under the corrected rules, so all records follow one rule set; but guard-touched episodes got a
fresh draw while the others kept their first, which overstates the TurtleBot's SR by an estimated 1.7 points (from how often each
episode was guard-touched across the three repeats). A 1500 s wall-clock cap ended three cylinder episodes (one ApexNav, two ASCENT)
before their 500 steps.

| Fault | Symptom | Root cause | Detector / fix | Episodes affected |
|---|---|---|---|---|
| Frozen RGB with live depth | identical saved frames; planner scores the same image | CycloneDDS best-effort 1.2 MB image subscriptions died silently in the bridge | bridge watchdog (re-subscribe on stale rgb/depth, skew guard); DDS pinned to loopback; validity rule on distinct frames | 3 of 28 (scene 00861, first batch) |
| Planner never acts | INIT forever | same DDS stall on the depth stream | evaluator aborts run (exit 3), orchestrator restarts and resumes | 5 of 28 (recorded as 0-step, discarded) |
| Perception blackouts (2–8 min) | both slots idle, GPU idle | (a) shared client lock files starving one client; (b) non-thread-safe VLM Flask servers under two clients → HTTP 500 → 20–30 s client retries | servers single-threaded; per-slot lock dirs; 15 s sync timeout with per-step counters; validity rule (≥3 stalled steps after warm-up) | 6 + 4 of 28 (00861), then 0 |
| Handshake deadlock (Habitat mode) | planner in WAIT_ACTION_FINISH, evaluation waiting for an action | one lost message on the websocket path; ApexNav's loop has no recovery | 60 s watchdog re-sends ACTION_FINISH | 1 event in 200 episodes |
| Planner memory growth | ≈0.2 GB per episode | maps/clouds not released on episode reset | planners restarted at every scene-pair start | none (prevented) |
| Container-start disturbance | ~2 min perception lag on the other slot | GPU/EGL load + DDS discovery bursts | lockstep scene pairs (both slots start together); reruns absorb the rest | ≤1 per scene pair |
| Startup warm-up | first 4–8 steps wait the full 15 s sync timeout | two perception nodes initialising against shared servers | excluded from the stall rule (10-step grace); recorded | — |
| Body sinks through the scan (TurtleBot) | body leaves its storey for the fall net | contact forces in a cluttered pocket push the wheeled body through the one-sided scan mesh (DART) | evaluator flags a fall with no scanned floor below as a physics fault; quarantine and rerun | 6 of 600 C4-ps episodes |

## Appendix B — Benchmark parity checklist (Table 1)

Table 1 lists, item by item, what is held fixed between the two simulators and what differs by construction.

| Item | Habitat (ApexNav C0) | Gazebo (C2) | Held fixed? |
|---|---|---|---|
| Scenes | HM3D v0.2 val, 36 houses | same houses, uncompressed GLB → static model; full-resolution textured visual; decimated triangle-mesh collision (≈200 k faces; 37 k on 00861) | scenes yes; collision geometry is Gazebo-only |
| Episodes | ObjectNav v2 episodes: start pose, goal view points, `geodesic_distance` | identical, transformed to the ROS frame by the fixed Habitat→ROS map `(−z, −x, y)` | yes |
| Actions | `MOVE_FORWARD` 0.25 m, `TURN_LEFT/RIGHT` 30°, `LOOK_UP/DOWN` 30°, `STOP` | same vocabulary; executed by velocity control over time | vocabulary yes; execution differs by construction |
| Blocked move | `allow_sliding=false`: no motion if the step leaves the navmesh | contact + stall → return to the pre-action pose (final contract); contact-abort as ablation | semantics matched (final), execution physical |
| Step budget | 500 | 500 | yes |
| Agent body | cylinder r 0.18 m, h 0.88 m; navmesh eroded by radius + 0.05 m cell | single rigid body r 0.18 m, 0.10–0.88 m, contact sensor; collision against the scan mesh (C4-ps: TurtleBot 4, Create 3 base r 0.17 m on wheels under gravity, camera mast) | radius yes; erosion vs mesh contact differs |
| Height | navmesh height (max climb 0.2 m) | height hold at the navmesh floor under the robot and 0.25/0.45 m ahead (§4) | yes (by construction) |
| Camera | 640×480, HFoV 79°, at 0.88 m, tilt ±30° | same intrinsics and pose; Gazebo ogre2 unlit render | geometry yes; renderer differs (condition R) |
| Depth | 0–5 m, normalised `/5` before the planner | same normalisation in the bridge | yes |
| Pose | noiseless GPS + compass, episode-relative | ground-truth model pose (C2) or slam_toolbox (C3), episode-relative | yes for C2; varied in C3 |
| Perception front end | ApexNav's Habitat script queries the perception servers once per step | ApexNav's ROS perception node queries the same servers for every received frame (4 Hz, ≈5 per action); the evaluator waits for the post-action result (15 s cap) | models yes; cadence differs (one per action in C2-ps); the ROS node also runs in Habitat (H-ROS) |
| Success | STOP within 0.2 m geodesic of a goal view point (ApexNav's setting; habitat-lab default 0.1 m) | same rule; geodesic from habitat-sim's PathFinder on the recomputed navmesh (identical to habitat-lab's `distance_to_goal` on all 200 episodes) | yes |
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
every condition as stacked bars. Among the 30 episodes that Habitat solves and C2 fails in at least two of three repeats, 16 end in a
false-positive stop in every failing repeat and 7 involve a wedge; 7 episodes go the other way. Against the mean of the two C0 runs
(75.5 %) instead of the first, the remainder to C2-ps is 2.8 points and the front-end cost (H-ROS) 6.5.

### C.2 Per category, per scene and repeatability
Table 4 gives per-category success for Habitat and C2, Fig. 5 also for C2-ps; Fig. 12 the per-scene difference for C2 and C3. The deficit
exceeds 25 points on 5 scenes; scene 00861 contributes 6 subset episodes, on which C2 is 11 points above Habitat. The per-scene Spearman
correlation between Habitat and single C2 repeats is 0.40–0.59, between Habitat and the C2-ps mean 0.62, and between C3 and Habitat
0.48. Table 9 and Fig. 7 give the pairwise agreement of the three C2 repeats: of the 153 episodes Habitat solves, 91 are solved in all
three repeats; of the 47 it fails, 7 are solved in all three and none in exactly two.

### C.3 Collision model and timing
The collision ablation (Table 6, Fig. 10) runs the progress executor on the 22 subset episodes of scenes 00815, 00821 and 00861 with
three repeats per variant: the decimated mesh with radius 0.18 m and clearance 0.10 m (baseline, 78.8 ± 10.5 %, 1.2 contacts per
episode), the full-resolution mesh with clearance 0.20 m (77.3 ± 7.9 %, 1.4) and the full-resolution mesh with the navmesh radius
0.23 m (66.7 ± 10.5 %, 4.6 contacts, 2.3 wedged episodes per repeat). Our decimated mesh is slightly more permissive than the
full-resolution one; neither resolves thin scan geometry faithfully. Fig. 11 shows per-action execution times, perception waits and
planner response times for C2 repeat 1 (16 of 34 446 steps reached the 15 s perception cap).

### C.4 Other agents and the wheeled body
Tables 14 and 15 give the full per-agent comparison (per-repeat agreement, McNemar p, contacts) and the TurtleBot split with SPL.

### C.5 Scene and episode matching
Fig. 2 shows scene 00861 at one episode's start floor with its start, goal instances and view points, and three identical poses rendered
by both simulators; Table 8 gives the renderer comparison per scene.
