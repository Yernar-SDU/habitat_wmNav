"""
Gazebo Harmonic + HabitatBot in a converted HM3D world.
  ros2 launch habitatbot_gz sim.launch.py world:=/data/gazebo/worlds/00861-GLAQ4DNUx5U_unlit.sdf x:=.. y:=.. z:=.. yaw:=.. \
      pose_source:=gt|slam|gt_drift headless:=true
Starts: gz sim server (headless rendering, unlocked RTF), robot spawn, ros_gz parameter_bridge, habitat_iface_bridge,
        static TFs (base_link->camera_link/lidar_link), and slam_toolbox when pose_source=slam.
"""
import os
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, ExecuteProcess, TimerAction
from launch.conditions import IfCondition, UnlessCondition
from launch.substitutions import LaunchConfiguration, PythonExpression, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
from ament_index_python.packages import get_package_share_directory


def generate_launch_description():
    share = get_package_share_directory("habitatbot_gz")
    models_dir = "/ws/src/gazebo_track/habitatbot_description/models"
    args = [
        DeclareLaunchArgument("world", description="world .sdf path"),
        DeclareLaunchArgument("x", default_value="0.0"), DeclareLaunchArgument("y", default_value="0.0"),
        DeclareLaunchArgument("z", default_value="0.05"), DeclareLaunchArgument("yaw", default_value="0.0"),
        DeclareLaunchArgument("pose_source", default_value="gt"),
        DeclareLaunchArgument("headless", default_value="true"),
        DeclareLaunchArgument("gui", default_value="false"),
        DeclareLaunchArgument("robot_model", default_value="habitatbot", description="model dir under habitatbot_description/models (habitatbot | habitatbot_c20 | habitatbot_r23 | habitatbot_dd)"),
        DeclareLaunchArgument("publish_mode", default_value="continuous", description="bridge observation cadence: continuous (publish_rate) | per_step (one observation per evaluator handshake, Habitat protocol)"),
        DeclareLaunchArgument("render_url", default_value="", description="render-swap: URL of the host render_server.py (Habitat renderer); empty = Gazebo camera"),
        DeclareLaunchArgument("rgb_gain", default_value="1.0", description="bridge multiplies RGB by this gain before publishing /habitat/camera_rgb (exposure-matched condition; 1.0 = off)"),
    ]
    world = LaunchConfiguration("world"); pose_source = LaunchConfiguration("pose_source")
    env = dict(os.environ)
    env["GZ_SIM_RESOURCE_PATH"] = models_dir + ":/data/gazebo/models:" + env.get("GZ_SIM_RESOURCE_PATH", "")

    gz_server = ExecuteProcess(
        cmd=["gz", "sim", "-r", "-s", "-v", "1", "--headless-rendering", world], output="screen", additional_env=env,
        condition=IfCondition(LaunchConfiguration("headless")))
    gz_full = ExecuteProcess(
        cmd=["gz", "sim", "-r", "-v", "1", world], output="screen", additional_env=env,
        condition=UnlessCondition(LaunchConfiguration("headless")))

    spawn = TimerAction(period=4.0, actions=[Node(
        package="ros_gz_sim", executable="create", output="screen",
        arguments=["-name", "habitatbot", "-file", PathJoinSubstitution([models_dir, LaunchConfiguration("robot_model"), "model.sdf"]),
                   "-x", LaunchConfiguration("x"), "-y", LaunchConfiguration("y"), "-z", LaunchConfiguration("z"), "-Y", LaunchConfiguration("yaw")])])

    bridge = Node(package="ros_gz_bridge", executable="parameter_bridge", output="screen",
                  parameters=[{"config_file": os.path.join(share, "config", "ros_gz_bridge.yaml"), "use_sim_time": False}])

    # Gazebo stamps sensor data with sim time; every ROS node that does TF lookups must run on sim time too (/clock is bridged)
    iface = TimerAction(period=6.0, actions=[Node(package="habitat_iface_bridge", executable="bridge_node", output="screen",
                                                  parameters=[{"pose_source": pose_source, "use_sim_time": True, "rgb_gain": ParameterValue(LaunchConfiguration("rgb_gain"), value_type=float), "render_url": ParameterValue(LaunchConfiguration("render_url"), value_type=str), "publish_mode": ParameterValue(LaunchConfiguration("publish_mode"), value_type=str)}])])

    tf_cam = Node(package="tf2_ros", executable="static_transform_publisher", arguments=["--x", "0", "--y", "0", "--z", "0.83", "--frame-id", "base_link", "--child-frame-id", "habitatbot/camera_link/rgbd"], parameters=[{"use_sim_time": True}])
    tf_lidar = Node(package="tf2_ros", executable="static_transform_publisher", arguments=["--x", "0", "--y", "0", "--z", "0.25", "--frame-id", "base_link", "--child-frame-id", "habitatbot/base_link/lidar"], parameters=[{"use_sim_time": True}])
    slam = TimerAction(period=8.0, actions=[Node(package="slam_toolbox", executable="async_slam_toolbox_node", output="screen",
                                                 parameters=[{"odom_frame": "odom", "base_frame": "base_link", "map_frame": "map",
                                                              "scan_topic": "/scan", "use_sim_time": True, "resolution": 0.05,
                                                              "max_laser_range": 12.0, "minimum_travel_distance": 0.1,
                                                              "minimum_travel_heading": 0.1, "transform_publish_period": 0.05}],
                                                 condition=IfCondition(PythonExpression(["'", pose_source, "' == 'slam'"])))])
    # slam_toolbox (Jazzy) is a lifecycle node: it subscribes to /scan only after configure + activate
    slam_cond = IfCondition(PythonExpression(["'", pose_source, "' == 'slam'"]))
    slam_configure = TimerAction(period=14.0, actions=[ExecuteProcess(cmd=["ros2", "lifecycle", "set", "/slam_toolbox", "configure"], output="screen", condition=slam_cond)])
    slam_activate = TimerAction(period=18.0, actions=[ExecuteProcess(cmd=["ros2", "lifecycle", "set", "/slam_toolbox", "activate"], output="screen", condition=slam_cond)])
    return LaunchDescription(args + [gz_server, gz_full, bridge, spawn, iface, tf_cam, tf_lidar, slam, slam_configure, slam_activate])
