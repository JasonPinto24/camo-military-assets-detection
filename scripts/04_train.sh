#!/bin/bash
source /mnt/c/gazebo/camo_assets/env.sh
cd /tmp && python3 /mnt/c/gazebo/camo_assets/scripts/train_yolo.py ${1:-60}
