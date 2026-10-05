#!/bin/bash
# Build the ROS 2 Jazzy + Harmonic + ApexNav image. Context = gazebo_track/ (contains third_party/ApexNav).
set -e
cd "$(dirname "${BASH_SOURCE[0]}")/.."
docker build -f docker/Dockerfile.ros2-jazzy -t apexnav-jazzy:latest .
