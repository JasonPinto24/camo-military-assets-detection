#!/bin/bash
source /opt/ros/jazzy/setup.bash
cd /mnt/c/gazebo/camo_assets
colcon build --symlink-install --base-paths src --build-base ~/camo_build --install-base ~/camo_install 2>&1 | tail -n 8
