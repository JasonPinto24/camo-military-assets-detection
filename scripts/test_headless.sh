#!/bin/bash
source /mnt/c/gazebo/camo_assets/env.sh
cd /tmp
gz sim -s -r --headless-rendering /mnt/c/gazebo/camo_assets/worlds/savanna.sdf > /tmp/gzsim.log 2>&1 &
GZ=$!
sleep 25
ros2 run ros_gz_bridge parameter_bridge /camo/camera/image@sensor_msgs/msg/Image[gz.msgs.Image > /tmp/bridge.log 2>&1 &
sleep 4
python3 /mnt/c/gazebo/camo_assets/scripts/snap.py /mnt/c/gazebo/camo_assets/build/frame0.png
tail -15 /tmp/gzsim.log
kill $GZ; pkill -f parameter_bridge
