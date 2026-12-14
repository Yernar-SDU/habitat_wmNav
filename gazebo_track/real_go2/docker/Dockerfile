# Image for the real-robot check: the study's ApexNav/Gazebo image plus the RealSense ROS 2 driver and Unitree's ROS 2
# message packages (unitree_api for sport-mode requests, unitree_go for robot state). Build on a machine with internet:
#   docker build -t apexnav-real:latest gazebo_track/real_go2/docker
# and copy to the laptop with  docker save apexnav-real:latest | gzip > apexnav-real.tar.gz ; docker load < apexnav-real.tar.gz
FROM apexnav-jazzy:latest
RUN apt-get update && apt-get install -y --no-install-recommends ros-jazzy-realsense2-camera ros-jazzy-rosidl-generator-dds-idl git \
    && rm -rf /var/lib/apt/lists/*
RUN git clone --depth 1 https://github.com/unitreerobotics/unitree_ros2.git /tmp/unitree_ros2 \
    && git -C /tmp/unitree_ros2 rev-parse HEAD > /opt/unitree_ros2_commit.txt \
    && mkdir -p /opt/unitree_ws/src \
    && cp -r /tmp/unitree_ros2/cyclonedds_ws/src/unitree/unitree_api /tmp/unitree_ros2/cyclonedds_ws/src/unitree/unitree_go /opt/unitree_ws/src/ \
    && bash -c "source /opt/ros/jazzy/setup.bash && cd /opt/unitree_ws && colcon build --merge-install" \
    && rm -rf /tmp/unitree_ros2 /opt/unitree_ws/build /opt/unitree_ws/log
COPY entrypoint_real.sh /entrypoint_real.sh
RUN chmod +x /entrypoint_real.sh
ENTRYPOINT ["/entrypoint_real.sh"]
