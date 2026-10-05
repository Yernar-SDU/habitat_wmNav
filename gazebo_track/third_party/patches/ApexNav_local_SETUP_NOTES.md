
## 2026-09-14 (evening): Gazebo track week-1 progress

Working (all under `gazebo_track/`, details in `GAZEBO_TRACK_PLAN.md`):
- `docker/Dockerfile.ros2-jazzy` → image `apexnav-jazzy:latest` (5.0 GB): ROS 2 Jazzy + Gazebo Harmonic + ApexNav `ros2-jazzy`
  C++ planner (6 packages) + rosbridge + slam_toolbox. Our packages (`habitat_iface_bridge`, `objectnav_evaluator`,
  `habitatbot_gz`) build inside the container into `gazebo_track/.colcon/` (bind-mounted, sourced by the entrypoint).
- `hm3d2gz/convert_scene.py`: HM3D GLB → Gazebo model+world. **HM3D GLBs are stored Z-up** (scene config `up=[0,0,1]`);
  mesh transform GLB→ROS is a −90° yaw `(y, -x, z)`; episodes use Habitat→ROS `(-z, -x, y)`. Verified on 00861 against
  the navmesh. Static collision = decimated triangle mesh (200k faces). Rendering verified (textured HM3D room, EGL in
  container). Do NOT put an SDF `<material>` on the scene visual (it replaces the GLB textures).
- Physics engine findings (Harmonic): **dartsim segfaults** on the static trimesh (also at 37k faces); **bullet (classic)**
  has no working joint velocity control; **bullet-featherstone** works but ignores collision `<pose>` offsets inside a link
  (every collision must sit at its link origin) and drove both wheels the same way under a turn command (diff-drive
  turning broken). Adopted: featherstone + `habitatbot` as a single gravity-free body moved by `VelocityControl`, world
  `<gravity>0 0 0</gravity>` → hovers at navmesh height like Habitat's agent, walls block it (wall test: 4×0.25 m, then
  0.05 m + contact, further pushes 0.000 m, no tunnelling). Diff-drive variant kept as `habitatbot_dd` for later.
- `objectnav_evaluator/executor.py`: forward 0.25 m achieved 0.241–0.248 m, turns 30° achieved 29.2° (tolerance since
  tightened), tilt ±30° works (PID retuned: mass 0.4 kg, P 1.5). Contact sensor works.
- `habitat_iface_bridge`: publishes `/habitat/*` at the 10 Hz camera rate; **depth normalized** `min(d,5)/5` (planner expects
  Habitat's normalize_depth); poses relative to `/evaluator/episode_origin` (Habitat GPS+compass convention).
- Planner containers: `planner0` (domain 0, rosbridge :9090, for Gazebo) and `planner1` (domain 1, :9091, for Habitat).
- Host: conda `apexnav` (py3.9) = habitat-sim 0.3.1 + torch 2.6 cu124 + habitat-lab 0.3.1 + lavis (spacy<3.8 pin) +
  GroundingDINO built with conda-forge `cuda-nvcc 12.4` and the `.cu` patch (`value.type()`→`value.scalar_type()`,
  but keep `.is_cuda()` calls) + MobileSAM + ApexNav (`--no-deps -e .`, imports rely on cwd = ApexNav root) + roslibpy.
  `ros2shim` loopback self-test passes through rosbridge. Geodesic service `objectnav_evaluator/host/geodesic_server.py`
  on :8765 uses navmeshes recomputed with agent radius 0.18 / height 0.88 (`hm3d2gz/recompute_navmesh.py`).
- Open: episode `info.geodesic_distance` (14.85 m for GLAQ4DNUx5U ep0) ≠ navmesh geodesic to view points (10.7 m recomputed,
  10.2 m shipped) — SPL uses the episode value as Habitat does; success uses our geodesic ≤ 0.2 m. To be cross-checked
  against habitat-lab's DistanceToGoal on identical poses.
- Placeholder `ApexNav/data/datasets/objectnav/mp3d/v1/val/val.json.gz` (category mapping only) because
  `habitat_evaluation.py` reads it unconditionally; replace when the real MP3D dataset is installed.
