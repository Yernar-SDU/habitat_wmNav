# Manuscript master (9 Nov 2026 restructure after the review: Introduction with related work, Simulation Environments, State-of-the-Art Navigation Models, results in words; 9 Oct 2026 extension before that)

Conventions: citations as `[key]` placeholders; "Fig. N" / "Table N" are figure/table keys that `latex/build_tex.py` renumbers
(main-paper floats: Figs. 1, 14, 3, 13, 15, 17 and Tables 16 and 3; everything else, Table 17 with the full simulator comparison
included, is cited by its supplement S-number; the appendices never cite a main-paper float by number and carry no `[key]`
citations, because the supplement has neither the main floats nor a bibliography). Prose rules:
`PAPER_STYLE_RULES.md` section E, checked by `latex/check_prose.py`. Companions: `PAPER_PLAN.md`, `SETUP_NOTES.md`,
`tables/T3c_headline.md`.

## 1. Introduction

Object-goal navigation (ObjectNav) places an agent in an unseen house and asks it to reach an instance of a named category from egocentric RGB-D and pose `[objectnav-revisited]`. Most of this research runs in Habitat `[habitat, habitat2]`, a simulator that renders photorealistic indoor scans at several thousand frames per second and moves the agent kinematically along a navigation mesh. The scans come from Matterport3D `[mp3d]`, Gibson `[gibson]` and, at the largest scale, the 1000 buildings of HM3D `[hm3d]`, whose semantic annotations `[hm3dsem]` define the current ObjectNav episodes `[hm3d-objectnav]`. The protocol fixes six target categories, a stop action that ends the episode, and success when the agent stops near a view point of a goal instance `[objectnav-revisited, hm3d-objectnav]`. Agents are ranked by success rate (SR), by success weighted by path length (SPL) `[spl]` and by its soft variant `[softspl]`. Published agents differ in protocol details such as action spaces and success radii `[wmnav, vlmnav]`.

Early ObjectNav systems were modular. They built a geometric map with SLAM, explored it by driving to frontiers between known and unknown space `[yamauchi1997]`, and recognised the target with a closed-set detector such as YOLO `[yolo]` or Mask R-CNN `[maskrcnn]`. Learned modular agents replaced the hand-designed exploration policy. SemExp `[semexp]` predicts long-term goals on a top-down semantic map, and PONI `[poni]` learns potential functions that point towards the target from static maps, without interaction. End-to-end agents map pixels directly to actions, trained with reinforcement learning at scale (DD-PPO `[ddppo]`) or by imitation of human demonstrations (Habitat-Web `[habitatweb]`, PIRLNav `[pirlnav]`). All of them recognise only the categories they were trained for.

Vision–language models removed this restriction. CoW `[cow]` and ZSON `[zson]` used CLIP `[clip]` to ground an open-vocabulary goal in images without ObjectNav training. ESC `[esc]`, L3MVN `[l3mvn]` and VLFM `[vlfm]` then established the recipe that the strongest zero-shot agents follow: a frontier map plus a language-grounded score of where the target is likely to be. Later agents differ mainly in the map and its fusion rule: scene graphs `[sgnav]`, geometric-affordance maps `[gamap]`, dynamic chain-of-navigation prompts `[instructnav]`, unified goal graphs `[unigoal]`, world models `[wmnav]`, adaptive exploration with target-centric fusion `[apexnav]`, and further variants `[aecnav, sysnav, ascent]`. Their dominant failure is the *false-positive stop*, in which the agent stops in front of an object it mistakes for the target; ApexNav and AECNav counter it with re-verification `[apexnav, aecnav]`. VLMnav `[vlmnav]` goes further and lets a VLM choose actions directly. Real-robot evidence for these agents is small, from 6 to 190 trials `[vlfm, apexnav, aecnav, sysnav]`.

Habitat's numbers rest on a kinematic abstraction. The agent is a cylinder that teleports 0.25 m along the navigation mesh, turns by exactly 30°, reads noiseless pose and never touches anything. Earlier sim-to-real studies show that this abstraction leaks. For PointNav, disabling wall sliding raised the correlation between simulated and real success from 0.18 to 0.84 `[kadian2020]`. For ObjectNav, end-to-end policies fell from 77 % to 23 % success on a real robot while modular ones held `[gervet2023]`. Simulator shortcuts also change what end-to-end ImageNav policies learn `[monaci2025imagenav]`, although large ImageNav studies find simulation predictive of real performance `[silwal2023]`. The VLMnav authors report a "drastic decrease" in success when sliding is disabled `[vlmnav]`.

Physics has entered the evaluation only partially. ROS-X-Habitat `[rosxhabitat]` enabled physics inside Habitat, which lowered SPL from 0.495 to 0.455 and added stuck episodes, and its authors judged importing Matterport scenes into Gazebo "not practical". Habitat 2.0 `[habitat2]` and Habitat 3.0 `[habitat3]` add rigid-body physics for rearrangement and simulated humans for collaboration, while ObjectNav benchmarks still move a kinematic agent on the navigation mesh `[hm3d-objectnav]`. Outside Habitat, Gazebo-based VLM navigation systems are demonstrations or are evaluated in Habitat `[seek]`. A 900-trial TurtleBot 4 study in Gazebo uses named locations and reports no SPL `[sensors2026]`, and Gazebo has been found to over-estimate perception accuracy relative to a ray-traced simulator `[robocup-gz-isaac]`. Human-aware navigation platforms built on ROS 2, such as HuNavSim `[hunavsim]` and Arena 4.0 `[arena4]`, benchmark navigation among simulated people, not object search. No HM3D or Gibson scene has, to our knowledge, been run in Gazebo before.

Evaluation practice adds a second gap: confidence intervals and repeats are rarely reported for VLM navigators (exceptions: `[fastslow, goat]`), and latency almost never `[rtnav]`. Taken together, no VLM ObjectNav agent has been evaluated under physics on the episodes of its own Habitat benchmark with the same metrics.

This work addresses that gap with a sim-to-sim transfer study (Fig. 1). ApexNav `[apexnav]`, an open state-of-the-art zero-shot agent, moves from Habitat into Gazebo Harmonic `[gazebo]` and ROS 2 `[ros2]` with its planner unchanged, and the same HM3D episodes are replayed in Gazebo copies of their scenes. Paired, repeated measurements on 200 episodes from all 36 validation scenes decompose the difference, and VLFM `[vlfm]`, ASCENT `[ascent]` and a wheeled TurtleBot 4 test how far the findings generalise. A naive port loses 23.0 success points, mostly through two properties of the evaluation protocol (Fig. 13). The first is the *executor*, the rule that decides what a discrete forward action means when a body meets a wall. The second is the *perception cadence*, how often the agent perceives between actions. Once both match Habitat, the remaining difference is not significant, and it disappears when the same perception front end runs in both simulators. Rendering has no measurable effect, VLFM and ASCENT transfer the same way, and the wheeled body loses most severely on episodes with steps it cannot climb.

The three contributions of this paper are as follows. **(i)** An open Habitat-to-Gazebo transfer benchmark for ObjectNav in which three zero-shot agents run unmodified in both simulators. It comprises a scene converter, a Habitat-equivalent robot and a TurtleBot 4, a metric-matched evaluator, a Habitat ROS server and validity rules. **(ii)** A causal decomposition of the transfer gap into executor semantics, perception cadence, perception front end, rendering, collision model, pose source, body and run-to-run variance, with paired statistics over repeats. **(iii)** A protocol for physics-grounded evaluation of VLM navigators: an explicit executor contract, a stated perception cadence, repeats with agreement statistics, and episode-level validity rules.

## 2. Simulation Environments

### 2.1 Habitat-Sim, habitat-lab and HM3D

Habitat-Sim `[habitat]` renders a reconstructed scan and moves the agent on a navigation mesh, the walkable floor precomputed for a given agent radius and height. The habitat-lab library defines tasks, episodes and metrics on top of it. An ObjectNav action is executed in a single simulator step. The forward action moves the agent 0.25 m along the mesh, a turn rotates it by 30°, and a tilt action pitches the camera by 30°. A forward step that would leave the mesh either slides along its boundary or, with sliding disabled, leaves the agent where it was. Pose comes from a noiseless GPS and compass sensor, and the agent receives exactly one observation per action. Simulated time does not pass between actions, so a slow perception step costs wall-clock time but changes nothing in the world. HM3D `[hm3d]` provides 1000 building-scale scans; its semantic release `[hm3dsem]` annotates objects in a subset, and the ObjectNav v2 episodes `[hm3d-objectnav]` use 36 of these houses for validation.

### 2.2 ROS 2 and Gazebo Harmonic

Gazebo `[gazebo]` is the standard simulator of the ROS ecosystem. Its Harmonic release simulates links, joints, sensors and contacts with a choice of physics engines, among them DART `[dart]`, Bullet and Bullet-Featherstone, and renders cameras with OGRE 2. ROS 2 `[ros2]` connects the simulator to the robot software through topics, and the ROS–Gazebo bridge passes sensor data and commands between the two. A robot is a model of links and joints, driven by controllers that track velocity commands, so an action takes time and its outcome depends on contact. Simulation time advances continuously, paced to wall-clock time in this study, while the robot software runs on its own timers and exchanges messages asynchronously. The same software can drive a real robot, and the TurtleBot 4, built on the iRobot Create 3 base, ships with an official Gazebo simulation.

### 2.3 Differences between the simulators (Table 16)

Table 16 contrasts the two simulators where they differ most, and Table 17 in the supplement lists every aspect. Habitat abstracts the body away: an action is an instant displacement on the mesh, and the agent sees the world once per action. Gazebo executes the same action as motion of a body that can touch the scan, and its camera streams at a fixed rate whether or not the agent is ready. These differences are what a deployment inherits, and the experiments of §5 isolate them one at a time. Gazebo is also slower: an episode takes more than four times as long as in Habitat.

| Aspect | Habitat | Gazebo |
|---|---|---|
| Body | point on a mesh eroded by the agent radius | rigid cylinder (HabitatBot) or wheeled TurtleBot 4 |
| Action execution | instant: forward 0.25 m, turn or tilt 30° | velocity control over time |
| Blocked move | slides along the mesh boundary, or no motion with sliding disabled | defined by the executor (§4) |
| Height and steps | follows the mesh; climbs up to 0.2 m | held at the mesh floor (HabitatBot); climbs 1.5 cm (TurtleBot 4) |
| Rendering | Habitat-Sim renderer | OGRE 2, unlit scan textures; frames darker by a global factor |
| Time and sensing | stepped; one observation per action | continuous, paced to wall-clock time; camera stream at 4 Hz |

## 3. State-of-the-Art Navigation Models

### 3.1 A common modular architecture

The three agents studied here share one modular architecture (Fig. 14). Depth and pose build a top-down obstacle map whose frontiers mark the boundary of explored space. An open-vocabulary detector and an image–text matching model score what the camera sees, and the scores are fused into a semantic value map. A goal selector picks a frontier to explore or a detected object to approach. A local planner turns the goal into the benchmark's discrete actions. The agents differ in the value map, the goal selector and the verification before stopping.

### 3.2 ApexNav

ApexNav `[apexnav]` keeps an obstacle map, frontiers, a BLIP-2 value map and a map of object point clouds. Its exploration is adaptive. When frontier values are spread out and the best stands far above the mean, it plans a short tour over the high-value frontiers; otherwise it drives to the closest one. Its target-centric fusion keeps a confidence per label for every object cloud, so a detection that later views do not confirm fades. A language model, queried once per category beforehand, lists the classes that are easily confused with the target and sets a detection threshold.

### 3.3 VLFM

VLFM `[vlfm]` scores each camera frame with BLIP-2's image–text similarity to a prompt that names the target. It projects the score into the field of view on a top-down value map and explores the frontier with the highest value. When the detectors find the target (YOLOv7 and GroundingDINO, with MobileSAM masks), a PointNav policy trained by reinforcement learning drives the robot to it. The same policy drives the robot to the chosen frontier.

### 3.4 ASCENT

ASCENT `[ascent]` targets multi-floor houses. It keeps one map per floor, detects stairs by combining an object detector with a semantic segmentation network, and climbs them by following a waypoint just ahead of the robot. Frontiers are ranked by a value map. After a first exploration, a frontier within 3 m is taken directly. Otherwise a language model chooses among the three best, given the room type and the objects seen towards each. On a multi-floor house, a second prompt decides whether to change floors.

### 3.5 Shared perception models

The three agents draw on a common set of perception models, served as shared processes. ApexNav and VLFM detect COCO classes with YOLOv7 `[yolov7]` and other classes with GroundingDINO `[groundingdino]`, segment detections with MobileSAM `[mobilesam]` and score images with BLIP-2's image–text matching (ITM) `[blip2]`. ASCENT replaces YOLOv7 by the D-FINE detector `[dfine]` and adds RAM++ image tagging `[ramplus]`, a scene classifier, a stair segmentation network and the Qwen2.5-7B language model `[qwen25]`.

## 4. Executing Discrete Actions on a Physical Body

### 4.1 Three executors

In Habitat, with wall sliding disabled as in ApexNav's evaluation, a forward step that would leave the navigation mesh does not move the agent at all. A physical body has no mesh, so its controller must decide when a move is blocked. We call this rule the *executor*, and an action that it stops before completion a *blocked move*.

*Contact-abort*, the natural first implementation, drives at 0.5 m/s and aborts the move when the contact sensor fires. After one grazing contact the body rests 1–2 cm from a wall, the sensor keeps firing, and every later forward in every heading is vetoed (Fig. 3a). The episode then *wedges*, which we define as at least 10 blocked forwards. Nothing in the geometry prevents motion: teleporting the robot to the same pose gives no contact and a free drive.

*Progress* blocking aborts a move only when a contact coincides with no forward progress, less than 5 mm in 0.15 s. This removes the veto. In an early wall test the zero-gravity body then pitched and rode up the wall (76° after 18 pushes), which an attitude and height hold prevented.

The *final contract* has four parts. (i) Blocking is progress-based. (ii) A blocked move returns the body to its pre-action position and yaw, so a forward either completes its 0.25 m or changes nothing, as in Habitat. (iii) Velocity control holds roll, pitch and height. (iv) The height reference follows the mesh floor under the body and 0.25 m and 0.45 m ahead of it, so raised floors and stairs are traversed as in Habitat (Fig. 3c). Without (iv), 10 cm raised bathroom floors block the robot (Fig. 3b).

### 4.2 What remains physical

The final executor still differs from Habitat in measurable ways. A blocked forward is an out-and-back excursion that the camera stream observes. Grazing contacts along walls are allowed and recorded, mostly in bathrooms and narrow passages. The collision volume is a 0.18 m cylinder against the scan mesh, whereas Habitat confines a point to a mesh eroded by the radius plus one 0.05 m cell. Some episodes therefore still wedge (§6.2). We propose (i)–(iv) as the default contract for discrete-action VLM navigators on physical or physically simulated platforms and release the implementation.

## 5. Experiments

### 5.1 Conditions

Two simulators should disagree only where a physical world would disagree with a kinematic abstraction. Everything that is a choice of the *agent* is therefore held fixed: scenes, episodes, actions, camera, success rule, planner and perception models (Table 1 in the supplement). Only the *world* changes.

**C0** is Habitat with ApexNav's own evaluation and wall sliding disabled, as published; **C1** enables sliding (reference scene only). **C2**, the main physics condition, is Gazebo with the final executor of §4 and ground-truth pose, and **C3** replaces that pose with SLAM Toolbox `[slamtoolbox]` on a 2-D lidar. Four variants of C2 change one thing each: the contact-abort executor (§4), an *exposure-matched* bridge that scales every RGB frame by the measured renderer gain, Habitat-rendered frames (**C2-hr**), and one observation per executed action (**C2-ps**). **R** compares the renderers at identical poses, and a collision ablation varies mesh resolution, body radius and clearance. **C4-ps** is C2-ps with a wheeled TurtleBot 4 under gravity. **H-ROS** serves an agent's own ROS process from Habitat-Sim through a *Habitat ROS server* with the bridge's interface and release rule, one observation per action. It isolates the deployment front end from the world. **C2-ps-sync** and **H-ROS-sync** release the planner only when both perception results of a frame have arrived.

### 5.2 Scenes, robots and episodes

The 36 HM3D v0.2 validation scenes `[hm3d]` are converted into static Gazebo models with a textured visual mesh and a decimated collision surface. The robot, HabitatBot, is Habitat's agent with a collision volume: a rigid upright cylinder of radius 0.18 m with Habitat's camera at 0.88 m. The world has no gravity, and the controller holds the body at the mesh floor height (§4). The TurtleBot 4 of C4-ps is the official Create 3 base with the same camera on a mast; relative to the scan, its camera sits lower than Habitat's. It runs under gravity, and guards emulate its cliff sensors.

Episodes are the ObjectNav v2 episodes `[hm3d-objectnav]`. A stratified subset of 200 episodes, 3–8 per scene and 33–34 per category, is frozen with identical start poses, goal view points and geodesic reference lengths in both simulators (Fig. 2). App. C gives the physics engines, the sensors and the episode matching.

### 5.3 Protocol and metric parity

ApexNav's ROS 2 planner consumes RGB-D frames, pose and perception results in Habitat's conventions and publishes discrete actions. In C0 these come from ApexNav's Habitat evaluation script, which queries the perception servers once per step. In Gazebo a bridge republishes the simulated sensors in the same conventions, and ApexNav's ROS perception node, from its real-robot release, queries the same servers for every frame it receives. An evaluator node replaces habitat-lab's step loop. It executes each action with the executor of §4 and releases the planner on the first perception result of the post-action frame. Success follows ApexNav's rule, a stop within 0.2 m geodesic distance of a goal view point. While the body moves, the bridge publishes at 4 Hz, so in C2 the perception stack processes about five frames per action. C2-ps removes this cadence difference.

### 5.4 Validity, repeats and statistics

Failure modes that a kinematic loop lacks, such as frozen sensor streams, perception stalls and planner deadlocks, are detected per episode, and affected records are quarantined and rerun under rules fixed before the subset runs (App. A). Because the planner runs on real-time timers, identical episodes diverge between *repeats*. Most conditions therefore run two or three times (Table 3 and App. C), and single-run conditions are read against the spread of the repeated ones. All comparisons are paired on identical episodes: exact McNemar tests `[mcnemar]` on success, Wilcoxon signed-rank tests on SPL, and 95 % bootstrap confidence intervals for means and paired differences. They use per-episode success averaged over a condition's repeats.

### 5.5 Agents and implementation

ApexNav `[apexnav]` runs from the authors' public ROS 2 release with its planner unmodified; infrastructure patches do not alter decisions (Table 10), and its 500-step budget is kept. VLFM `[vlfm]` and ASCENT `[ascent]` run from their public code with their own HM3D configurations, behind thin ROS wrappers that read the same topics and share the perception servers (§3.5). VLFM and ASCENT each run once through the Habitat ROS server and three times in C2-ps. Two simulator instances run in lockstep on one machine; App. C gives the hardware and run times.

## 6. Results and Analysis

### 6.1 The reference scene

On scene 00861, where the benchmark was developed, the executor accounts for the entire gap. Habitat C0 solves 85.7 % of the 28 episodes and the contact-abort executor only 53.6 %, mostly because the body wedges against walls (Table 2 and Fig. 4). The final executor reaches 92.9 % in each of two repeats, level with Habitat. Wall sliding in Habitat (C1) lowers success to 75.0 %, the opposite of its effect on other agents, but the difference is not significant. ApexNav's planner assumes that a blocked move leaves the agent where it was, and sliding breaks that assumption. The scene is not representative, however: it is one of five scenes on which Gazebo beats Habitat (§6.2).

### 6.2 The frozen subset: decomposition of the gap

On the subset, Habitat C0 reaches 76.5 % success (Table 3 and Fig. 13). A naive port with the contact-abort executor reaches 53.5 %, 23.0 points lower, and a quarter of its episodes wedge. The final executor recovers almost half of this gap: C2 reaches a mean of 64.0 % over three repeats, a deficit of 12.5 points that is significant in every repeat. Perception cadence explains most of the rest. Releasing one observation per action (C2-ps) raises success to 72.7 %, and each C2-ps repeat beats each C2 repeat on identical episodes. The remaining 3.8 points to Habitat are not significant. The decomposition is sequential: each step is measured with the preceding changes in place, so the parts add up by construction but could interact. Neither change touches the planner or the perception models: two choices that Habitat makes implicitly at the interface between agent and world account for most of the naive port's loss.

### 6.3 Anatomy of the residual

Fig. 15 shows how the outcomes change. Relative to Habitat's 47 failures, each C2 repeat adds about 25. Most of them are false-positive stops, which rise from 24 to 43–48 episodes. The planner's own stuck verdict becomes more frequent, the step budget runs out about as often, and the no-frontier outcome disappears (Table 5). The excess is mostly contact-free: more than half of the episodes that Habitat solves and a C2 repeat fails have no contact at all. In these episodes the agent stops in front of an object that it takes for the target. Such stops also lie farther from the goal in Gazebo than in Habitat (App. C), which marks them as misidentifications of distant objects. The loss is broad: every category loses (Table 4), and Gazebo is below Habitat on 28 of the 36 scenes (Fig. 12). A loss this diffuse points to a systematic difference in the agent's loop, which the next two subsections examine.

### 6.4 Rendering is not the cause

Differences in rendering are a plausible cause of false-positive stops, so they were tested directly. At 240 identical poses (condition R), Gazebo's frames are darker than Habitat's by a global factor (Fig. 8, Table 8). The detector's label sets agree on only about half of the poses. Matching the exposure (+1.2 points) and replacing Gazebo's frames by Habitat-Sim renders at the robot's pose (C2-hr, −1.5 points) leave success unchanged within noise. With Habitat's own pixels, the Gazebo agent still stops in front of things that Habitat's agent passes. The renderer differences are real, but they have no measurable effect on this agent.

### 6.5 Perception cadence

What the rendering tests leave is the loop, and one property of the loop is not physical at all: how often the agent perceives. With the camera streaming at 4 Hz, ApexNav's perception node fuses about five detections per action in C2, several of them from mid-motion viewpoints, whereas Habitat delivers exactly one. Releasing one observation per executed action (C2-ps) lowers false-positive stops from 43–48 to 37–39 episodes, and it also reduces stuck verdicts, wedges and blocked forwards (Table 5). In one episode of scene 00829 (Fig. 16 in the supplement), all three C2 repeats stop at a sofa about 6 m from the target toilet without a single contact, while Habitat and C2-ps reach it. C2-ps gains most on toilets, chairs and plants, and it is better than the C2 mean on 24 scenes and worse on 5. The fewer contacts and stuck verdicts suggest that the cadence acts through the planner's map as well as through the stop decision.

### 6.6 The perception front end

The remainder to Habitat is not physics either. C0 uses ApexNav's Habitat evaluation script, which delivers the detections and the image–text score of a frame together. Every Gazebo condition instead uses the ROS perception node of ApexNav's real-robot release, which publishes the two results as separate messages, and the evaluator releases the planner on the first. Run inside Habitat through the Habitat ROS server (H-ROS), this front end costs 8.0 points against C0. Waiting for both results (H-ROS-sync) recovers most of this loss, and the remainder is not significant. In Gazebo the release rule makes no measurable difference (C2-ps-sync); the cause of this asymmetry was not isolated. With the same front end in both worlds, Gazebo is level with Habitat under either release rule. Once executor, cadence and front end match, physics and rendering cost this agent nothing measurable.

### 6.7 Pose source, collision model and variance

Replacing ground-truth pose by SLAM Toolbox (C3) lowers success to 51.5 %, 12.5 points below C2, and doubles contacts and blocked forwards (Table 7). C3 inherits C2's cadence, so this cost is measured on top of it. The collision-model ablation (Table 6) finds no effect of mesh resolution or clearance, whereas the navmesh-equivalent radius of 0.23 m costs 12 points. These scenes show no transfer gap, however, so the ablation cannot rule out a collision effect where the gap is.

Identical episodes change outcome between Gazebo repeats. Two repeats agree on 80–81 % of episodes, and 71 % have the same outcome in all three (Fig. 7, Table 9). Habitat, driven by the same real-time planner, agrees with itself on 94.0 %, so about two thirds of Gazebo's flip rate comes from the physical loop, including its asynchronous perception release. Condition means are stable to one or two points over three repeats. A single episode's outcome is therefore weak evidence about a condition, whereas repeated means are reliable.

### 6.8 Other agents and a wheeled body

Fig. 17 repeats the central comparison for two more agents and a wheeled body (details in Tables 13–15). VLFM gains 3.5 points and ASCENT loses 0.5 between Habitat and C2-ps, and neither difference is significant. ASCENT is blocked far more often than the other agents in Habitat as well as in Gazebo, so its contacts are a property of the agent. The TurtleBot 4 loses 11.8 points against the cylinder. On the 27 episodes whose shortest path contains a rise above 1.5 cm or a drop deeper than 5 cm, success falls to 28.4 %. These are thresholds, raised bathroom floors and stairs, which the Create 3 base cannot climb. On the other 173 episodes the loss is 7.9 points, which includes the effect of the TurtleBot's lower camera (§5.2). Wedges against walls become more frequent, the cliff guard holds the robot at drops, and a few episodes end with the robot tipped over. The body also exposes an agent property that a cylinder hides: when a turn is refused, ApexNav repeats it instead of turning the other way.

## 7. Discussion

### 7.1 What transfers, and what the gap is made of

The physics simulator exposed three properties of grounding and deployment. The first is how a body executes a discrete action, the second how often the agent perceives, and the third how the perception node hands its results to the planner. All three are invisible in Habitat's own evaluation and all three are present on a real robot. A deployment must implement a blocked-move policy in its controller. A ROS perception node consumes frames at the camera rate, and a planner that does not wait for it acts on partial results. For ApexNav the front end alone is worth 8.0 points in Habitat, so the Habitat protocol overstates deployed success before physics, body and pose error are added. A plausible mechanism for the cadence effect is that the extra frames, some taken in mid-motion, give the detector more chances to produce a confident false detection. The fusion then accepts it as the target; this mechanism was not tested directly. Rendering changed the detector's outputs but not the outcomes. A real body adds steps it cannot climb, tip-overs and refused moves.

### 7.2 Recommendations for physics-grounded VLM-navigation results

(1) State the executor contract (blocked-move semantics, height following, attitude hold) and report blocked moves and contacts per episode. (2) State the perception cadence in observations per action and match it to the reference benchmark. (3) Run at least three repeats, report mean ± sd and per-episode agreement, and never attribute a single episode's outcome to a condition. (4) Pair episodes across simulators, with exact paired tests and confidence intervals on the paired difference. (5) Fix infrastructure validity rules in advance and report exclusions and reruns. (6) Test rendering causally, by exposure matching and a render swap, before invoking it. (7) Evaluate on many scenes; the single-scene result here had the wrong sign. (8) Evaluate the deployed perception front end in the source simulator as well.

### 7.3 Limitations

We study three zero-shot modular agents and no learned end-to-end policy, because PIRLNav's checkpoints are no longer available, and ASCENT runs its language model at 4-bit precision. The headline uses ground-truth pose, and C3 quantifies one estimator. The cylinder hovers under velocity control. The TurtleBot cannot climb, so 13.5 % of the episodes have no drivable shortest path for it. Its cliff guards act on the scan, whose holes and thin geometry no collision model resolves faithfully. In the cylinder model the camera's near-clip plane cuts the top of the mast when ApexNav looks down (1.9 % of the image). A mast behind the lens does not change C2-ps measurably (App. C). Planner timing depends on host load, which lockstep scheduling bounds. With 200 episodes a condition's success rate has a confidence interval of about ±6 points, so category- and scene-level effects are indicative. No real robot was run.

## 8. Conclusion

Zero-shot VLM object navigators were run unmodified in Habitat and in a physics simulator on identical HM3D episodes, and the transfer gap was decomposed with paired, repeated measurements. For ApexNav a naive port loses 23.0 success points. Most of the loss comes from the executor's blocked-move semantics and from the perception cadence, and the remainder vanishes when both simulators use the same perception front end. Rendering contributes nothing measurable, estimated pose costs a further 12.5 points, and VLFM and ASCENT transfer without measurable loss. A wheeled TurtleBot 4 loses most severely on episodes with steps it cannot climb. The pipeline, the executor contract and the protocol are released so that physical evaluations of VLM navigators can be compared with the kinematic numbers they extend.

## Abstract

Object-goal navigation (ObjectNav) agents that pair vision–language models with frontier-based exploration now achieve the strongest zero-shot results on the HM3D benchmark. These results come from Habitat, a kinematic simulator in which the agent moves along a navigation mesh without physical interaction, and it is unclear how much of this performance survives on a physical body. This work measures the transfer of such agents from Habitat to the Gazebo physics simulator. Its benchmark converts HM3D scenes into Gazebo worlds, reproduces Habitat's robot, episodes and metrics, and runs unmodified agents in both simulators. A direct port of ApexNav loses 23.0 success points. Paired, repeated experiments trace most of this loss to two properties of the evaluation protocol: how a physical body executes a blocked discrete action, and how often the agent perceives between actions. Once both match Habitat, the remaining difference is not significant, and it vanishes when the same perception front end runs in both simulators. Rendering has no measurable effect, and VLFM and ASCENT also transfer without measurable loss. A wheeled TurtleBot 4 loses 11.8 points, most severely on episodes whose shortest path contains steps it cannot climb. The benchmark, the action-execution contract and the evaluation protocol are released.

## Appendix A — Infrastructure faults found while building the benchmark (Table 10)

Table 10 lists every infrastructure fault met during development, its root cause, the detector or fix, and the episodes it touched. The validity rules derived from it use three counters recorded per episode: the number of distinct RGB frames per step, the steps that waited the full perception timeout after a warm-up grace, and whether the planner acts at all. The rules were fixed on scene 00861, where 18 records were quarantined and rerun, before the subset runs. In those runs they quarantined and reran four records for perception stalls (one contact-abort and three Habitat ROS server records) and five TurtleBot records for physics faults.

Separately, the first three TurtleBot repeats had been repaired after two corrections of its cliff guards by rerunning only the episodes in which a guard had fired (26 and 121 records). The corrections were a turn guard after a fall down a stair edge, and ignoring unscanned slits narrower than 8 cm, which had boxed the robot in. That selective rerun gave those episodes a fresh draw while the others kept their first. It overstated success by 4.0 points [0.3, 7.7] against three fresh repeats under the final rules, which we report. A 1500 s wall-clock cap ended three cylinder episodes (one ApexNav, two ASCENT) before their 500 steps.

| Fault | Symptom | Root cause | Detector / fix | Episodes affected |
|---|---|---|---|---|
| Frozen RGB with live depth | identical saved frames; the planner scores the same image | CycloneDDS best-effort 1.2 MB image subscriptions died silently in the bridge | bridge watchdog (re-subscribes on a stale RGB or depth stream, skew guard); DDS pinned to loopback; validity rule on distinct frames | 3 of 28 (scene 00861, first batch) |
| Planner never acts | the planner stays in its initial state | same DDS stall on the depth stream | the evaluator aborts the run and the orchestrator restarts and resumes it | 5 of 28 (recorded as 0-step, discarded) |
| Perception blackouts (2–8 min) | both slots idle, GPU idle | (a) shared client lock files starving one client; (b) non-thread-safe VLM Flask servers under two clients → HTTP 500 → 20–30 s client retries | servers single-threaded; per-slot lock directories; 15 s sync timeout with per-step counters; validity rule (≥ 3 stalled steps after warm-up) | 6 + 4 of 28 (00861), then 0 |
| Handshake deadlock (Habitat mode) | the planner waits for the end of the previous action while the evaluation waits for an action | one lost message on the websocket path; ApexNav's loop has no recovery | a 60 s watchdog re-sends the action-finished message | 1 event in 200 episodes |
| Planner memory growth | ≈ 0.2 GB per episode | maps and point clouds not released on episode reset | planners restarted at every scene-pair start | none (prevented) |
| Container-start disturbance | ~2 min perception lag on the other slot | GPU/EGL load + DDS discovery bursts | lockstep scene pairs (both slots start together); reruns absorb the rest | ≤ 1 per scene pair |
| Startup warm-up | first 4–8 steps wait the full 15 s sync timeout | two perception nodes initialising against shared servers | excluded from the stall rule (10-step grace); recorded | — |
| Body sinks through the scan (TurtleBot) | body leaves its storey for the fall net | contact forces in a cluttered pocket push the wheeled body through the one-sided scan mesh (DART) | the evaluator flags a fall with no scanned floor below as a physics fault; quarantine and rerun | 5 of 600 C4-ps episodes |

## Appendix B — Simulators and benchmark parity

### B.1 The two simulators in full (Table 17)

Table 17 compares Habitat and Gazebo, as configured in this study, in every aspect that the experiments touch; the paper's simulator table keeps the six rows in which they differ most.

| Aspect | Habitat | Gazebo |
|---|---|---|
| World | navigation mesh of the scan, precomputed for the agent | static scan model with a triangle-mesh collision surface |
| Body | point on a mesh eroded by the agent radius | rigid cylinder (HabitatBot) or wheeled TurtleBot 4 |
| Action execution | instant: forward 0.25 m, turn or tilt 30° | velocity control over time |
| Blocked move | slides along the mesh boundary, or no motion with sliding disabled | defined by the executor (§4) |
| Height and steps | follows the mesh; climbs up to 0.2 m | held at the mesh floor (HabitatBot); climbs 1.5 cm (TurtleBot 4) |
| Collision | none; the mesh boundary is the only constraint | contacts with the scan mesh, recorded per step |
| Rendering | Habitat-Sim renderer | OGRE 2, unlit scan textures; frames darker by a global factor |
| Pose | noiseless GPS and compass | ground truth or SLAM estimate |
| Time and sensing | stepped; one observation per action | continuous, paced to wall-clock time; camera stream at 4 Hz |
| Episode loop | habitat-lab's step loop | an evaluator node over ROS 2 topics and the ROS–Gazebo bridge |
| Time per episode | 61 s | 272 s |

### B.2 Benchmark parity checklist (Table 1)

Table 1 lists, item by item, what is held fixed between the two simulators and what differs by construction.

| Item | Habitat (ApexNav C0) | Gazebo (C2) | Held fixed? |
|---|---|---|---|
| Scenes | HM3D v0.2 val, 36 houses | same houses, uncompressed GLB → static model; full-resolution textured visual; decimated triangle-mesh collision (≈200 k faces; 37 k on 00861) | scenes yes; collision geometry is Gazebo-only |
| Episodes | ObjectNav v2 episodes: start pose, goal view points, geodesic distance | identical, transformed to the ROS frame by a fixed axis permutation | yes |
| Actions | forward 0.25 m, turn left or right 30°, look up or down 30°, stop | same vocabulary; executed by velocity control over time | vocabulary yes; execution differs by construction |
| Blocked move | wall sliding disabled: no motion if the step leaves the navigation mesh | contact + stall → return to the pre-action pose (final contract); contact-abort as ablation | semantics matched (final), execution physical |
| Step budget | 500 | 500 | yes |
| Agent body | cylinder r 0.18 m, h 0.88 m; navmesh eroded by radius + 0.05 m cell | single rigid body r 0.18 m, 0.10–0.88 m, contact sensor; collision against the scan mesh (C4-ps: TurtleBot 4, Create 3 base r 0.17 m on wheels under gravity, camera mast) | radius yes; erosion vs mesh contact differs |
| Height | navmesh height (max climb 0.2 m) | height hold at the navmesh floor under the robot and 0.25 m and 0.45 m ahead (§4) | yes (by construction) |
| Camera | 640×480, HFoV 79°, at 0.88 m, tilt ±30° | same intrinsics and pose; Gazebo OGRE 2 unlit render | geometry yes; renderer differs (condition R) |
| Depth | 0–5 m, divided by 5 m before the planner | same normalisation in the bridge | yes |
| Pose | noiseless GPS + compass, episode-relative | ground-truth model pose (C2) or SLAM Toolbox (C3), episode-relative | yes for C2; varied in C3 |
| Perception front end | ApexNav's Habitat script queries the perception servers once per step | ApexNav's ROS perception node queries the same servers for every received frame (4 Hz, ≈5 per action); the evaluator waits for the post-action result (15 s cap) | models yes; cadence differs (one per action in C2-ps); the ROS node also runs in Habitat (H-ROS) |
| Success | stop within 0.2 m geodesic of a goal view point (ApexNav's setting; habitat-lab default 0.1 m) | same rule; geodesic from Habitat-Sim's path finder on the recomputed navmesh (identical to habitat-lab's distance-to-goal measure on all 200 episodes) | yes |
| SPL / Soft-SPL / DTG | habitat-lab | same formulas from the stored geodesic reference | yes |
| Planner | ApexNav ROS 2 planner, authors' public release (version pinned in the artifact) | same binary, same container image | yes |
| Perception servers | GroundingDINO, YOLOv7, MobileSAM, BLIP-2 ITM | same processes, shared | yes |
| Time | simulator-stepped, no wall-clock | real-time planner timers; simulation paced to wall-clock time (real-time factor 1) | differs |

## Appendix C — Additional results

### C.1 The reference scene

Table 2 and Fig. 4 give the reference-scene results with paired tests against Habitat C0. Wall sliding (C1) makes no significant difference (McNemar p = 0.45), the contact-abort executor does (p = 0.022), and the final executor is level with C0 (p = 0.69). Seven of the contact-abort executor's 13 failures are wedges, and 9 of its 28 episodes wedge in all. Under the final contract the 28 episodes have 0.4 contacts and 0.1 blocked forwards per episode, and Habitat C0 reaches an SPL of 44.4. Without floor following, raised bathroom floors caused 27–41 blocked forwards on three episodes of two scenes, against 0–1 with it. On this scene the final executor recovers 39.3 points against contact-abort.

### C.2 Decomposition detail

Table 11 lists every repeat of every subset condition with 95 % bootstrap confidence intervals, Soft-SPL, distance to goal and wall time. Habitat C0 reaches 76.5 % [70.5, 82.5] with an SPL of 39.4, and its own repeat differs by −2.0 points with 94.0 % agreement. Gazebo C2 reaches an SPL of 32.8 ± 1.6, and its success deficit of 12.5 points has a paired 95 % CI of [−17.7, −7.3]. The deficit is significant in every repeat (McNemar p < 0.001), as is the SPL deficit (Wilcoxon p ≤ 0.044). With the contact-abort executor 54 of the 200 episodes wedge, and the final executor cuts the share of wedged episodes from 27 % to 9 %. The executor contract recovers 10.5 points [5.0, 15.8] against contact-abort, and C2-ps adds 8.7 points [4.2, 13.0] to C2. Each C2-ps repeat beats each C2 repeat on identical episodes, with 27–38 wins against 10–16 losses. McNemar p is at most 0.073 in all nine pairings and at most 0.036 in seven of them. The remaining 3.8 points to Habitat are not significant (p = 0.13–0.76; agreement 79.5–82.0 %; CI [−8.7, 1.3]). Exposure matching changes C2 by +1.2 points [−2.7, 4.8], and the Habitat renderer (C2-hr) by −1.5 [−7.5, 4.2]. Estimated pose (C3) costs 12.5 points [−19.7, −5.7] on top of C2.

Soft-SPL falls less than SPL (42.4 → 37.6), and the final distance to goal rises from 1.14 to 3.7 m because false-positive stops happen far from the target. Table 12 gives the change of each outcome class relative to Habitat in percentage points, for C2 and C3. Fig. 6 shows the paired outcome tables of the three C2 repeats and the per-episode SPL. Of the 30 episodes that Habitat solves and C2 fails in at least two of three repeats, 16 end in a false-positive stop in every failing repeat and 7 involve a wedge. Seven episodes go the other way. Against the mean of the two C0 runs (75.5 %) instead of the first, the remainder to C2-ps is 2.8 points and the front-end cost (H-ROS) 7.0.

### C.3 Outcome classes and false-positive stops

Table 5 and Fig. 9 give the outcome classes of every condition. Relative to Habitat's 47 failures, C2 adds 25 per repeat. False-positive stops rise from 24 to 43–48 episodes, which accounts for 10.7 of the 12.5 points. The planner's stuck verdict rises from 4 to 12–15 episodes (4.7 points), and the step budget runs out about as often (11 against 11–16). The no-frontier outcome disappears (7 to 0, −3.5 points). Of the episodes that Habitat solves and a C2 repeat fails, 56–64 % have no contact at all, and 31–37 of the false-positive stops occur without a single blocked forward. In C2-ps, stuck verdicts fall to 2–6 episodes, wedged episodes from 18–20 to 10–14, and blocked forwards from 3.6 to 2.2 per episode.

Gazebo's false-positive stops happen farther from the goal than Habitat's (Fig. 18). The median distance, pooled over repeats, is 5.4 m in C2 and 4.3 m in C2-ps against 2.3 m in C0. Fig. 19 shows the camera view at six false-positive stops of the first C2 repeat, selected by a fixed rule; four of the six follow no contact at all.

### C.4 Rendering

Condition R renders 240 poses (20 scenes × 12) in both simulators (Fig. 8, Table 8). The renderers differ mainly in exposure: Gazebo's unlit render is darker by a global factor of 1.65, and matching brightness raises SSIM from 0.65 to 0.86. BLIP-2 ITM scores correlate at r = 0.87 (0.91 after matching). YOLOv7 label sets are identical on only 52 % of poses, and the detector reports more target-class objects in Gazebo's render (45–51 against 20–25 target labels present in only one renderer); matching brightness leaves this unchanged. Running C2 with the exposure-matched bridge (three repeats) gives 65.2 ± 1.3 %, 43–45 false-positive stops and no paired difference to C2 (McNemar p ≥ 0.34). The Habitat-rendered C2-hr gives 62.5 %, 45 false-positive stops and 75.5–76.5 % agreement with the C2 repeats (p ≥ 0.56).

### C.5 Perception cadence and front end

Per category, C2-ps raises toilets from 66 to 79 % (Habitat 85) and chairs from 68 to 83 % (Habitat 82). Plants rise from 44 to 58 % (Habitat 52), whereas beds fall further, from 78 to 74 % (Habitat 88). C2-ps beats the C2 mean on 24 scenes and loses on 5, and its repeats agree on 79.5–84.0 % of episodes, as C2 repeats do. In the example episode of §6.5 (scene 00829, episode 22, shortest path 7.0 m), the three C2 repeats stop after 75–79 actions, 6.3 m from the goal. The three C2-ps repeats succeed after 96–100 actions, and the two Habitat runs through the ROS server after 96 and 205 actions.

Run inside Habitat through the Habitat ROS server (H-ROS, two runs), ApexNav's ROS front end reaches 68.5 %, 8.0 points [−12.8, −3.5] below C0 (McNemar p ≤ 0.011). Waiting for both perception results (H-ROS-sync) recovers 5.3 points [1.0, 9.3] and reaches 73.8 %, 2.8 points below C0 and not significant. In Gazebo, C2-ps-sync reaches 72.3 ± 0.3 %, −0.3 points [−2.7, 1.8] against C2-ps. The perception waits are similar in both worlds (0.33 against 0.25 s), and the cause of the asymmetry was not isolated. With the same front end in both worlds, Gazebo differs from Habitat by +4.2 points [−0.4, 8.9] with first-message release and by −1.4 [−6.8, 3.6] with synchronous release. In a three-episode diagnostic of H-ROS, 30–47 % of steps were planned without one of the two perception results.

### C.6 Per category, per scene and repeatability

Table 4 gives per-category success for Habitat and C2, and Fig. 5 adds C2-ps. Fig. 12 shows the per-scene difference for C2 and C3. Gazebo is above Habitat on 5 scenes, and the deficit exceeds 25 points on 5 scenes. Scene 00861 contributes 6 subset episodes, on which C2 is 11 points above Habitat. The per-scene Spearman correlation between Habitat and single C2 repeats is 0.40–0.59, about as strong as between C2 repeats (0.38–0.58). It is 0.62 between Habitat and the C2-ps mean, and 0.48 between C3 and Habitat. Table 9 and Fig. 7 give the pairwise agreement of the three C2 repeats. Of the 153 episodes Habitat solves, 91 are solved in all three repeats; of the 47 it fails, 7 are solved in all three and none in exactly two. Over the three repeats, 98 episodes are always solved, 44 never and 58 sometimes. The per-episode SPL spread is 10.6 points in Gazebo against 1.9 in Habitat, and the flip rate 19 % against 6 %. The standard deviation of a condition's success rate over three repeats is 0.6–2.2 points.

### C.7 Pose source, collision model and timing

With SLAM Toolbox (C3), success is 51.5 % with an SPL of 28.2, significantly below each C2 repeat (McNemar p ≤ 0.006; Table 7). Contacts rise to 8.6 and blocked forwards to 7.7 per episode, 35 episodes wedge and false-positive stops rise to 60. The collision ablation (Table 6, Fig. 10) runs the progress executor on the 22 subset episodes of scenes 00815, 00821 and 00861, with three repeats per variant. The baseline, the decimated mesh with radius 0.18 m and clearance 0.10 m, reaches 78.8 ± 10.5 % with 1.2 contacts per episode. The full-resolution mesh with clearance 0.20 m reaches 77.3 ± 7.9 % with 1.4 contacts. With the navmesh radius of 0.23 m it reaches 66.7 ± 10.5 %, with 4.6 contacts and 2.3 wedged episodes per repeat. Habitat C0 reaches 77.3 % on the same episodes. Our decimated mesh is slightly more permissive than the full-resolution one, and neither resolves thin scan geometry faithfully. Gazebo takes 272 s per episode against Habitat's 61 s, almost all of it motion. Fig. 11 shows per-action execution times, perception waits and planner response times for C2 repeat 1; 16 of 34 446 steps reached the 15 s perception cap.

### C.8 Other agents and the wheeled body

Tables 13–15 give the full comparison across agents and bodies, and Fig. 20 splits the TurtleBot results by episode type. VLFM reaches 63.5 % in Habitat and 67.0 ± 0.9 % in C2-ps. The paired difference is +3.5 points [−2.0, 9.2], with McNemar p ≥ 0.26 in each repeat. ASCENT reaches 68.0 % in Habitat and 67.5 ± 2.2 % in C2-ps. Its paired difference is −0.5 points [−6.8, 5.8], with McNemar p ≥ 0.48. ASCENT makes 21 blocked moves per episode in Habitat against 5–7 for the other agents, and 7 against 2 in Gazebo. ASCENT records no stop reason, so every failed ASCENT episode counts as a false-positive stop in Tables 13 and 14.

On the TurtleBot 4, ApexNav reaches 60.8 ± 1.9 % against 72.7 % on the cylinder, a paired difference of −11.8 points [−17.7, −6.3]. On the 27 step episodes it reaches 28.4 %, −37.0 points [−58.0, −14.8]. On the 173 drivable episodes it reaches 65.9 ± 2.5 % against 73.8 % on the cylinder. The paired difference there is −7.9 points [−13.3, −2.9]. Climb blocks are six times as frequent on step episodes as on drivable ones (13.6 against 2.3 per episode). Wedges against walls rise from 10–14 to 16–20 episodes per repeat, and 16–17 more episodes are held at drops by the cliff guard. The guard refuses 637–743 forwards per repeat, and 2–4 episodes per repeat end tipped over. A mast behind the lens changes C2-ps by +2.3 points [−2.0, 6.7]; the near-clip plane cuts 1.9 % of the image when ApexNav looks down.

### C.9 Scenes, robots and episode matching

Fig. 2 shows scene 00861 at one episode's start floor with its start, goal instances and view points, and three identical poses rendered by both simulators. Table 8 gives the renderer comparison per scene. The visual mesh is the full-resolution textured scan, rendered unlit because the lighting is baked into the textures. The collision surface is the scan's triangle mesh itself, decimated because a convex decomposition of whole houses times out. The collision meshes have about 200 k faces (37 k on scene 00861), against 268–464 k at full resolution. DART's mesh loader crashed on them without vertex normals, so the cylinder runs in Bullet-Featherstone. The cylinder spans 0.10–0.88 m and carries a contact sensor and a lidar, which only C3 uses. Its camera has a 79° horizontal field of view at 640×480 and a ±30° tilt joint. A repeat of the early wall test (§4) with the final body shows no ride-up even without the attitude and height hold, which the contract keeps as a safeguard.

The TurtleBot 4 is a differential drive of radius 0.17 m that climbs 1.5 cm, with the camera on a mast behind it. It runs in DART, because Bullet-Featherstone does not yaw a differential drive. Its world is the full-resolution scan above a flat net 1.5 cm below the scanned floor, which bridges scan holes. Footprint and turn guards emulate the Create 3's cliff sensors and refuse a move over a drop or an open void. Habitat's mesh floats 2–18 cm above the scanned floor, depending on the scene, with a median of 8.4 cm, so the cameras of Habitat and of the cylinder sit that much higher than the wheeled robot's. The geodesic reference uses a navigation mesh with radius 0.18 m, height 0.88 m and maximum climb 0.2 m. It matches habitat-lab's distance-to-goal measure at reset to the millimetre on all 200 episodes.

### C.10 Protocol and implementation details

The bridge normalises depth to 0–5 m and reports pose relative to the episode start, as Habitat does. The evaluator releases the planner on the first perception result after an action, with a 15 s cap, and computes SPL and Soft-SPL from the stored geodesic length. ApexNav's success radius of 0.2 m differs from habitat-lab's default of 0.1 m. In C2 the perception stack processes about five frames per action; the median over scenes is 4.9. C2, the exposure-matched condition, C2-ps, C2-ps-sync, C4-ps and the Gazebo conditions of VLFM and ASCENT run three times, C0 and ApexNav's two Habitat ROS server conditions twice, and the other subset conditions once. Bootstrap confidence intervals use 2 000 resamples. Two simulator instances run in lockstep on one machine (RTX 4090 with 24 GB, 24 cores). A 200-episode repeat takes about 10 h in Gazebo and 2.5 h in Habitat, including per-scene start-up. Habitat C0 is itself run twice, because the planner is the same real-time ROS process in both worlds.
