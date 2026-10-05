- 2026-09-15 01:30 C2 batch (scene 00861): first two failures vs Habitat successes are both "stuck" cases — tv_monitor idx3
  (27 blocked forwards then false-positive STOP 11.6 m away) and plant idx4 (153 blocked forwards). The plant episode ended at a
  pose that Habitat's navmesh marks **non-navigable** (clearance 0.0, 4.8 cm off the navmesh): the Gazebo collision world let
  the body enter a region Habitat forbids, then the planner (depth map says free) kept pushing into geometry. Two collision-model
  discrepancies to test after the batch: the 200k-face decimated collision mesh (variant `<scene>_fullcol`, full 408k faces,
  `convert_scene.py --decimate 0 --model-suffix _fullcol`) and the body's 0.10 m ground clearance vs Habitat's 0.2 m
  `agent_max_climb` (robot variant `habitatbot_c20`, collision spans 0.20–0.88 m). Orchestrator: `ROBOT_MODEL=habitatbot_c20
  WORLD_SUFFIX=_fullcol`. Note the evaluator's `world` name must match the world file's world name (`<scene>_fullcol`).
