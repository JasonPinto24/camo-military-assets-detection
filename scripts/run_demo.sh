#!/bin/bash
# usage: run_demo.sh [mode=yolo|baseline] [seed=42] [autostart=true|false]   (autostart=false: sit on the pad, fly by keyboard)
source /mnt/c/gazebo/camo_assets/env.sh
MODE=${1:-yolo}; SEED=${2:-42}; AUTO=${3:-true}
cd /mnt/c/gazebo/camo_assets/scripts
if [ "$(python3 -c "import json;d=json.load(open('../worlds/targets.json'));print(d.get('seed') if 'classes' in d else 'old-world')" 2>/dev/null)" != "$SEED" ] \
   || [ ! -f ../worlds/forest.sdf ]; then
  python3 gen_forest.py --seed $SEED
fi
cd /tmp && ros2 launch camo_ros demo.launch.py gui:=true rviz:=true mode:=$MODE autostart:=$AUTO
