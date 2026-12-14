# Real-robot check on a Unitree Go2: protocol

**Status: DRAFT.** The protocol, the episode list (`gazebo_track/real_go2/episodes.json`) and the analysis script
(`docs/paper/make_real_stats.py`) are frozen by one commit after the pilot runs and before the first data run. The paper cites
that commit. Anything changed after it is reported as a deviation (section 12).

Written 14 December 2026 for the IEEE Access version of *Transferring Zero-Shot Object-Goal Navigation Agents from Habitat to
Gazebo* (Akhmetbek, Parmash, Myrzabayeva, Zholtayev).

## 1. Question

In the simulators, ApexNav lost most of its Habitat-to-Gazebo gap through two protocol choices: how a blocked discrete move is
executed, and how many camera frames the agent perceives per action. The executor contract is already built into the robot
stack. This test asks whether the cadence finding also holds on a real robot. In Gazebo, releasing one observation per
executed action (C2-ps, 72.7 % success over three repeats) beat a 4 Hz camera stream during motion (C2, 64.0 %) by +8.7 points
[4.2, 13.0] on 200 paired episodes, with fewer false-positive stops (37-39 against 43-48 per repeat).

The agents are zero-shot: nothing is trained in Habitat, so the robot is not expected to do better than Habitat. The test does
not measure a sim-to-real gap either; it compares two cadences on the same robot.

## 2. Hypothesis

**H1.** On the Go2, one observation per executed action (R1) gives a higher success rate and fewer false-positive stops than a
4 Hz camera stream during motion (R2).

## 3. Conditions

| | R1 | R2 |
|---|---|---|
| Simulator counterpart | C2-ps | C2 |
| Bridge `publish_mode` | `per_step`: one observation at the start and one after each executed action | `continuous`: every camera frame at 4 Hz, also during motion |
| Planner release | first perception result after the action (15 s cap) | the same |

Everything else is identical, and the runner starts the bridge itself in the right mode for each run, so the condition cannot be
set by hand:

- robot, camera, mount, lighting rules, site, episodes, operators;
- ApexNav planner and perception node (ApexNav commit `1ec9d15` with the study's infrastructure patch,
  `gazebo_track/third_party/README.md`), with the node's constant detection threshold 0.5 (`APEXNAV_THRESHOLD_FROM_LLM` unset),
  as in C2 and C2-ps;
- the four perception servers on the same GPU workstation (GroundingDINO, BLIP-2 ITM, SAM, YOLOv7);
- the final executor contract (`objectnav_evaluator/executor.py`: progress-based blocking, return to the pre-action pose after a
  blocked move, holonomic step back), with the Go2 settings of section 5;
- the step budget and the success rule (section 8).

## 4. Robot, sensors and computers

- **Robot:** Unitree Go2 EDU with Unitree's built-in sport-mode walking controller, driven by velocity commands through
  `/api/sport/request` (`real_go2/go2_driver.py`). Unitree's own obstacle avoidance is switched off. Speed caps: 0.35 m/s forward,
  0.25 m/s sideways, 0.8 rad/s turning (the Gazebo cylinder ran at 0.5 m/s and 1.2 rad/s). The learned policy in `~/quadruped_sdu`
  is not used.
- **Camera:** Intel RealSense D435i on a fixed mount, colour 640×480 at 30 Hz with depth aligned to colour. Its height above the
  floor and its offset ahead of the body centre are measured on day 1 and entered as `CAM_H` and `camera_offset_x`. The intrinsics
  come from `camera_info` (`real_go2/scripts/camera_params.py`) and go to the planner (`cx, cy, fx, fy`) and to the perception
  node (horizontal field of view, camera height).
- **Contact:** the Go2's L1 lidar (`/utlidar/cloud`, `real_go2/proximity.py`) sets `/go2/obstacle_ahead` when a return lies in
  a corridor as wide as the body (0.42 m), about 0.1-0.6 m above the floor, closer than 0.30 m to the body's front face. This
  plays the role of the simulators' contact sensor: the driver refuses forward motion, the move stalls, and the executor
  declares it blocked. A return in a 0.10 m ring around the whole body (a 0.90 m × 0.50 m box) is an emergency stop.
- **Pose:** the Go2's odometry (`/utlidar/robot_odom`), relative to the pose at the start of each run; the same in both
  conditions. Checked on day 1 against a taped 5 m square.
- **Computers:** a laptop (Ubuntu 22.04), on the robot or carried right behind it, wired to the Go2 by Ethernet and to the
  camera by USB 3, runs every ROS 2 process (`apexnav-real` Docker image: RealSense driver, Go2 driver, proximity node, bridge,
  runner, planner container) and the perception node. The GPU workstation (RTX 4090) runs only the perception servers; the
  laptop reaches them through an SSH tunnel (`real_go2/scripts/vlm_tunnel.sh`). The servers have no authentication and are
  never exposed to the internet.

## 5. Executor settings on the Go2

Pilot-tuned values. The runner's defaults are listed here; the values in force are frozen with the protocol and stored in every
record (`executor` field).

| Setting | Go2 | Simulators |
|---|---|---|
| Forward step, turn step | 0.25 m, 30° | the same |
| Speed v, w | 0.35 m/s, 0.8 rad/s | 0.5 m/s, 1.2 rad/s (cylinder) |
| Done tolerance, rotation tolerance | 0.015 m, 1.0° | 0.004 m, 0.3° |
| Speed floors v, w | 0.10 m/s, 0.2 rad/s | 0.06 m/s, 0.12 rad/s |
| Stall detection (forward, turn) | 1.0 s, 1.0 s | none |
| Return after a blocked move | within 0.02 m and 1.5°, at most 2.5 s, 0.10-0.20 m/s | executor defaults |
| Wait until the body stands still after a move | twist below 0.02 m/s and 0.05 rad/s for 0.2 s, at most 1.0 s | none (rigid body) |
| Tilt actions (look down, look up) | no-ops: the camera is fixed | ±30° camera tilt |

ApexNav tilts the camera during its opening scan (look down at the first action, look up after the 360° turn). The fixed
RealSense cannot tilt, so both tilt actions are answered as no-ops, in both conditions.

## 6. Site and episodes

- **Site:** a cluster of SDU labs and offices with a connecting corridor, used at quiet hours. No stairs, no open drops and no
  glass walls in the driven area (the L1 does not see glass reliably).
- **Targets:** ApexNav's labels `potted plant` (pots placed on purpose where needed), `tv` (meeting rooms), `couch` (where a
  room has one) and `chair` (only from start marks with no chair in view). About 20 episodes, about 5 per category; where a
  category cannot be filled, plant or TV episodes take its place.
- **Each episode** in `episodes.json` has its index (its list position), the target category and label, a start mark taped on
  the floor with a heading arrow, the shortest walkable path from the mark to the nearest instance (measuring wheel), and a photo
  of the scene for the reset check. The list is fixed before the first data run and not changed afterwards.
- **Reset:** before every run the operator compares the scene with the photo and restores it (chairs, doors, plant positions).

## 7. Procedure

1. Bring-up checks of `gazebo_track/real_go2/README.md` each day: Ethernet link, odometry, camera, tunnel, remote stop,
   watchdog, proximity stop, battery above 40 %.
2. Every episode runs once in R1 and once in R2 in the same session, one directly after the other. R1 goes first on odd list
   positions and R2 on even ones (`real_metrics.order_for`).
3. The runner (`objectnav_evaluator/run_real_episodes.py`) shows the episode card. The operator places the robot on the mark
   facing the arrow, checks the scene against the photo and presses Enter. The odometry pose at that moment is the episode
   origin.
4. **Blind operator:** the runner's screen names the two runs of a pair "run 1/2" and "run 2/2", never their condition. The
   records keep the condition.
5. During the run the operator follows the robot with the Unitree remote in hand. Any intervention (remote stop, holding the
   robot, a person in the path) is ended by typing `a` + Enter; the run counts as a failure (intervention) and the operator notes
   the reason.
6. At STOP, at the step budget or after an abort, the operator measures and enters the outcome (section 8) and any notes
   (people, moved furniture, network trouble).

## 8. Outcome measures

- **Success** (`real_metrics.real_success`): the agent called STOP, the run was not aborted, the robot's body centre is within
  1.0 m of the nearest instance of the target category, and the instance is visible in the last saved frame. This is the
  real-world rule of Gervet et al. (2023); the simulators' 0.2 m view-point rule cannot be measured on a real floor.
- **Distance:** horizontal distance from the body centre (the middle of the torso, projected to the floor) to the nearest point
  of the nearest target instance, with a tape measure, to 0.05 m. Left blank when no instance is in sight.
- **Visibility:** the operator opens the last saved frame (the runner's prompt shows its path) and answers whether any part of a
  target instance is in it.
- **Outcome classes** (`real_metrics.outcome`): success, false-positive stop (STOP but not a success), step budget exhausted,
  intervention, other.
- **SPL and Soft-SPL** with the measured shortest path and the odometry path length.
- **Budget:** 500 actions, as in the simulators, and a 25-minute wall-clock cap per run.
- **Recorded per run** (`ep_*.json`): condition, run order and publish mode; every action with its achieved motion, contact,
  execution time, perception wait and planning wait; frames published (`rgb_frames`, `frames_per_action`); perception results
  received during the run (`perc_results`, one per processed frame and branch) and after it (`perc_results_drain`, a backlog);
  detections per action (`perc_per_action`); perception timeouts; blocked moves, releases and stalls; emergency stops; settle
  times; path length; final odometry pose; the operator's entries.

## 9. Analysis

`python3 docs/paper/make_real_stats.py logs/real/go2` writes `docs/paper/tables/T_real.md` and `numbers_real.json`.

- **Primary:** the difference in success, R1 − R2, in percentage points on the valid pairs, with a paired 95 % bootstrap
  interval over episodes (2000 resamples, seed 0) and the exact two-sided McNemar test on the discordant pairs. These are the
  paper's functions (`gazebo_track/analysis/paper_tables.py`).
- **Secondary:** false-positive stops, SPL, the other outcome classes, actions per run, path length, blocked moves, perception
  wait, backlog, emergency stops, and success by run order (first or second run of a pair), next to the Gazebo contrast.
- **Manipulation check:** R2 must deliver at least 3 detections per action (median over its runs). In the dry run on the
  workstation, R2 delivered 4.45 and R1 1.0; Gazebo C2 processed about 5 frames per action. If the network link cannot reach 3 on
  day 1, the laptop joins the workstation's campus network before the data runs. If R2 still delivers fewer than 3 in the data
  runs, the comparison is reported as not informative.
- **Decision rule:** H1 is *supported* if R1 is above R2 in success and has fewer false-positive stops, *partly supported* if R1
  is above R2 in success only, *not supported* if success is equal, and *contradicted* if R1 is below R2.
- **Power.** In Gazebo, each C2-ps repeat beat each C2 repeat with 27-38 wins against 10-16 losses out of 200 episodes. At those
  rates, 20 pairs give about 4.5 discordant pairs: the chance that R1 comes out above R2 is 0.76 (0.61-0.87 over the range of
  win and loss counts), the chance of a tie 0.13, and the chance of McNemar p < 0.05 in the right direction 0.03. Even 100 pairs
  would give only 0.46. The test is therefore a check of direction and of the mechanism (false-positive stops), not a
  significance test, and the paper reports it as such, with its interval.

## 10. Validity rules (fixed before the runs)

- A run with **three or more perception timeouts** (15 s without a perception result, i.e. a network failure) is invalid. The
  runner moves its record to `<condition>/invalid/` and repeats the run at once. A second invalid run is kept; the analysis
  excludes its pair and lists it.
- A safety intervention is a failure, not an invalid run.
- A run during which the scene changed (a person moved a target, a door was closed) is noted by the operator. It stays in the
  analysis and is listed.
- Pilot runs (four episodes per condition, from start marks not used in the data runs) are not analysed. Changes made after the
  pilot are listed in section 12 before the freeze.

## 11. Safety and privacy

- An operator with the Unitree remote stays within reach of the robot at every run. The runner arms the driver only during a run
  (`/operator/arm`), and the driver stops the robot when commands stop for 0.2 s, when odometry is stale, and when the
  proximity node reports an emergency or goes silent.
- The first motions of each day happen in an open room at low speed. Battery above 40 %. No runs on stairs or near drops.
- People in the building are told about the runs, and runs pause while someone is in the robot's path.
- Camera frames can show people. They stay on the lab's machines and are not committed to the public repository (only the
  per-episode records are). A video released as supplementary material shows only people who agreed to it.

## 12. Deviations from the simulator protocol (known in advance)

- The success rule is the real-world 1.0 m rule with visibility, not the 0.2 m view-point rule.
- The camera is a D435i with a horizontal field of view of about 55° at 640×480 (from `camera_info`; the simulators used 79°),
  mounted at the measured height instead of 0.88 m, and fixed (tilt actions are no-ops).
- Pose comes from the robot's odometry, not from ground truth. In Gazebo, estimated pose (C3) cost 12.5 points; here both
  conditions share the same pose source.
- Contact is a lidar proximity corridor, not a contact sensor. The legged robot needs looser executor tolerances, stall detection
  and a short wait until it stands still after each move (section 5).
- The shortest path is measured with a measuring wheel, not computed on a navigation mesh.
- The perception servers run on a remote GPU, so perception waits include network time.

Changes after the freeze: none yet.
