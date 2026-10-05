# gazebo_track — Habitat → Gazebo transfer study of ApexNav / WMNav (Scope S1)

Plan and rationale: `../GAZEBO_TRACK_PLAN.md`. Progress log: `../SETUP_NOTES.md` (dated entries from 2026-09-14).

## Layout
| Path | What |
|---|---|
| `docker/` | `Dockerfile.ros2-jazzy` → image `apexnav-jazzy` (ROS 2 Jazzy + Gazebo Harmonic + ApexNav C++ planner + rosbridge); `run.sh`, `build.sh` |
| `third_party/ApexNav` | ApexNav `ros2-jazzy` branch (clone). `GroundingDINO/`, `yolov7/` symlinked in as its README expects |
| `ros2shim/` | rclpy-compatible API over rosbridge (roslibpy) for Python 3.9 envs: shadow packages `rclpy`, `*_msgs`, `cv_bridge`, `message_filters`, `tf_transformations`. `selftest.py` = loopback test |
| `hm3d2gz/` | `convert_scene.py` (GLB→Gazebo model/world), `recompute_navmesh.py`, `episode_meta.py` |
| `habitatbot_description/` | `habitatbot` (hovering velocity-controlled body, used now), `habitatbot_dd` (diff-drive, parked) |
| `habitatbot_gz/` | `sim.launch.py` (gz server + spawn + ros_gz bridge + habitat_iface_bridge [+ slam_toolbox]), bridge YAML |
| `habitat_iface_bridge/` | Gazebo topics → Habitat contract (`/habitat/camera_rgb|camera_depth|odom|sensor_pose`), depth normalized by 5 m, poses relative to the episode origin |
| `objectnav_evaluator/` | `run_episodes.py` (Habitat's role for the planner: reset, label, trigger, handshake, metrics), `executor.py` (0.25 m / 30° / tilt), `host/geodesic_server.py` (habitat-sim PathFinder HTTP service) |
| `scripts/` | host setup + verify, HM3D download, `start_vlm_servers.sh`, `run_planner_container.sh`, `run_habitat_eval.sh` (G0), `run_gz_episodes.sh` (Gazebo episodes), `convert_all_scenes.sh`, debug scripts |
| `.colcon/` | in-container build/install of our ROS 2 packages (bind-mounted, sourced by the entrypoint) |

## Run recipes
```bash
# one-time
bash gazebo_track/scripts/verify_setup.sh
bash gazebo_track/docker/build.sh                      # image
bash gazebo_track/scripts/convert_all_scenes.sh        # worlds + navmeshes + episode metadata (data/gazebo/)
# services (host)
bash gazebo_track/scripts/start_vlm_servers.sh start   # GroundingDINO :12181, BLIP-2 :12182, SAM :12183, YOLOv7 :12184
conda activate apexnav && python gazebo_track/objectnav_evaluator/host/geodesic_server.py --port 8765 &
# planners (containers): domain 0 / :9090 for Gazebo, domain 1 / :9091 for Habitat
bash gazebo_track/scripts/run_planner_container.sh planner0 0 9090
bash gazebo_track/scripts/run_planner_container.sh planner1 1 9091
# Habitat (C0): ApexNav's own evaluation through the shim
ROS2SHIM_PORT=9091 bash gazebo_track/scripts/run_habitat_eval.sh hm3dv2 test_epi_num=0
# Gazebo (C2): one scene, selected episode indices
MAX_STEPS=500 SYNC=true bash gazebo_track/scripts/run_gz_episodes.sh 00861-GLAQ4DNUx5U GLAQ4DNUx5U run_name gt 0,1,2
```
Frames: mesh GLB(Z-up)→ROS is a −90° yaw `(y,−x,z)`; Habitat→ROS is `(−z,−x,y)`; the planner sees episode-relative poses (Habitat GPS+compass convention).
