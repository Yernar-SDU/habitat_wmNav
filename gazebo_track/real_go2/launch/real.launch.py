"""Robot-side stack of the real-robot check (the episode runner starts the bridge itself, one run at a time).

  ros2 launch /ws/src/gazebo_track/real_go2/launch/real.launch.py                         # real Go2 + RealSense D435i
  ros2 launch /ws/src/gazebo_track/real_go2/launch/real.launch.py backend:=fake camera:=fake frames:=<png dir>   # dry run

real: RealSense (namespace go2, 640x480 colour + aligned depth, 30 Hz) -> depth_to_m.py -> /go2/camera/depth_image;
      proximity.py (L1 -> /go2/obstacle_ahead); go2_driver.py backend ros (/cmd_vel -> sport-mode Move, /go2/odom).
fake: fake_camera.py and go2_driver.py backend fake (integrated pose, square room drives /go2/obstacle_ahead).
"""
import os
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, ExecuteProcess, IncludeLaunchDescription, OpaqueFunction
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def py(script, *args):
    return ExecuteProcess(cmd=["python3", os.path.join(HERE, script), "--ros-args", *args], output="screen")


def setup(context):
    backend = LaunchConfiguration("backend").perform(context); camera = LaunchConfiguration("camera").perform(context)
    acts = [py("go2_driver.py", "-p", f"backend:={backend}", "-p", f"stop_distance:={LaunchConfiguration('stop_distance').perform(context)}")]
    if backend == "ros":
        acts.append(py("proximity.py", "-p", f"stop_distance:={LaunchConfiguration('stop_distance').perform(context)}"))
    if camera == "realsense":
        from ament_index_python.packages import get_package_share_directory
        rs = os.path.join(get_package_share_directory("realsense2_camera"), "launch", "rs_launch.py")
        acts.append(IncludeLaunchDescription(PythonLaunchDescriptionSource(rs), launch_arguments={
            "camera_namespace": "go2", "camera_name": "camera", "rgb_camera.color_profile": "640x480x30",
            "depth_module.depth_profile": "640x480x30", "align_depth.enable": "true", "enable_gyro": "false", "enable_accel": "false",
            "pointcloud.enable": "false"}.items()))
        acts.append(py("depth_to_m.py"))
    else:
        acts.append(py("fake_camera.py", "-p", f"frames:={LaunchConfiguration('frames').perform(context)}"))
    return acts


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument("backend", default_value="ros", description="ros (real Go2) or fake"),
        DeclareLaunchArgument("camera", default_value="realsense", description="realsense or fake"),
        DeclareLaunchArgument("frames", default_value="", description="PNG folder for camera:=fake"),
        DeclareLaunchArgument("stop_distance", default_value="0.30"),
        OpaqueFunction(function=setup)])
