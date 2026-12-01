# Camouflaged Military Asset Detection with a Survey Drone — Gazebo + ROS 2 + YOLOv8

A simulated quadcopter takes off from a forest helipad, flies an autonomous **lawnmower search** over a
photo-textured 3D forest and finds **camouflaged military assets and tells them apart: soldiers, jeeps, tanks, tents
and camouflage netting**. Each asset comes painted in camouflage and also hidden under a net, and deer and bears act as
decoys. A YOLOv8 model trained on auto-labelled simulator data does the detecting; detections are **geolocated on the
terrain** and **scored per class against hidden ground truth** (found / right class / confusion matrix).

> This is a modified version of the original *Camouflage Detection with a Survey Drone* project (see Credits). The
> change of subtopic: instead of three coarse classes (person / vehicle-tent / animal) the detector now separates five
> military classes, with new tank and netting models, decoy animals and class-aware scoring.

> **Simulate. Learn. Search. Score.**
> A generated forest world → a detector trained on free, automatic labels → an autonomous search mission →
> a mission report (found / false alarms / recall / precision / position error).

A long, plain-language study guide (architecture, every file, every parameter, viva Q&A) is in
[`Camouflage_Detection_Project_Guide.pdf`](Camouflage_Detection_Project_Guide.pdf).

---

## Contents
1. [Features](#features)
2. [How it works](#how-it-works)
3. [Results](#results)
4. [Requirements](#requirements)
5. [Setup](#setup)
6. [Run the demo](#run-the-demo)
7. [The forest world](#the-forest-world)
8. [Training your own detector](#training-your-own-detector)
9. [Mission parameters](#mission-parameters)
10. [Project layout](#project-layout)
11. [Troubleshooting](#troubleshooting)
12. [Limitations and future work](#limitations-and-future-work)
13. [Credits and licences](#credits-and-licences)

---

## Features
- **Procedural forest world** (`scripts/gen_forest.py`): 240 m × 240 m hilly terrain with a stream valley, meadows and a
  winding trail; about 1,800 trees (broadleaf, birch, spruce, saplings, snags), about 40,000 grass tufts with wildflowers,
  ferns, shrubs, mossy rocks, stumps and logs. Every `--seed` gives a new layout.
- **Eleven hidden objects, five trained classes** (`config/classes.json`): `person` (camouflaged standing soldier,
  prone ghillie sniper, one plainly dressed control person), `jeep` (painted, and under a net), `tank` (painted, and
  under a net), `tent`, and `netting` (a stand-alone net over a supply dump). A deer and a bear are **decoys**: they are
  not labelled, so YOLO learns to ignore them and a confirmed detection on one counts as a false alarm.
  Netted jeeps and tanks versus an empty net is the hard case the classes were chosen for.
- **Auto-labelled dataset collection:** a bounding-box camera in the simulator gives exact boxes, so thousands of YOLO
  training images are produced with no manual labelling.
- **Two detectors:** fine-tuned YOLOv8n, and a classical colour-anomaly baseline that shows why camouflage is hard.
- **Autonomous mission:** take-off, terrain-following lawnmower search, 4-frame confirmation of each target,
  ray-cast geolocation onto the terrain height map, class chosen by a confidence-weighted vote over the confirming
  frames, return to launch, per-class scoring against ground truth.
- **Live visualisation:** Gazebo chase camera, an annotated live video window, and RViz (flight path + found-target markers).

## How it works

```
Gazebo (forest.sdf) --ros_gz_bridge--> /camo/camera/image --> detector_node (YOLO | baseline)
   drone + RGB cam + bbox cam                /camo/odom                  |  /camo/detections
        ^                                                                v
        +------------ /camo/cmd_vel <---------------------------- mission_node
                                   (lawnmower search, 4-frame confirm, terrain ray-cast geolocation, scoring)
```

| Node | Job |
|---|---|
| `detector_node` | Runs YOLOv8 (or the baseline) on each camera frame; publishes boxes and an annotated image |
| `mission_node` | State machine: TAKEOFF → SEARCH ⇄ CONFIRM → RTL → DONE, plus MANUAL (keyboard control); geolocates, confirms and scores targets |
| `viewer_node` | OpenCV window with the annotated feed and a status bar; keyboard teleop for manual flight |
| `dataset_node` | Teleports the drone around targets and saves images + YOLO labels (training data only) |

**Geolocation:** the bottom-centre pixel of a box is turned into a ray (pinhole camera, 57° down-tilt, drone heading) and
marched forward until it passes below the terrain height map. **Confirmation:** a target is only reported after 4
consistent detections (score ≥ 0.45) near the same ground position. **Scoring:** a confirmed detection within 6 m of a true
target (closest pairs matched first, one detection per target) is *located*; it is also *correct* if its class matches.
Everything else is a false alarm, and a detection on a decoy animal is counted separately.

## Results

Evaluated on **forest seed 42, which was not used for training** (one headless mission with the trained YOLOv8n model).
The model was trained on the auto-labelled dataset (about 2,250 frames, 60 epochs) and reached **mAP50 0.894** on the validation split.

| Metric | Value |
| --- | --- |
| Targets in world | 9 (+ 2 decoy animals) |
| Located (position only) | 9 / 9 (100% recall) |
| Located with the right class | 7 / 9 (78%) |
| Precision (position) | 82% (2 false alarms, 0 on decoys) |
| Camouflaged targets located | 8 / 8 |
| Plain control located | 1 / 1 |
| Mean position error | about 2.2 m |
| Flight time / distance | 326 s / 1382 m |

| Class | Targets | Located | Right class |
| --- | --- | --- | --- |
| person | 3 | 3 | 3 |
| jeep | 2 | 2 | 1 |
| tank | 2 | 2 | 1 |
| tent | 1 | 1 | 1 |
| netting | 1 | 1 | 1 |

**Observations**

- Every target was found, including the ghillie-suit prone person, and neither decoy (deer, bear) was flagged.
- The two errors are the jeep and the tank hidden **under camouflage netting**: both were classified as netting, because the net hides most of the vehicle's shape.
- Both false alarms are duplicate tracks about 4 m from a real target (a second tank track and a second netting track), not detections of empty ground.
- This is a single mission on a single unseen forest, so treat the numbers as indicative. More forests and repeated seeds would give tighter figures.

The full report is in `results/mission_summary.md`, with a per-target CSV in `results/mission_results.csv` and the raw data in `results/mission_report.json`.

## Requirements

| | |
|---|---|
| OS | Windows 11 with **WSL2** and **WSLg** (Linux GUI windows) |
| Linux | Ubuntu 24.04 in WSL2 |
| Simulator / robotics | Gazebo Harmonic, ROS 2 Jazzy (`ros-jazzy-desktop`, `ros-jazzy-ros-gz`) |
| Python | 3.12, PyTorch (CUDA build), Ultralytics YOLOv8, OpenCV, NumPy < 2, SciPy, Pillow |
| GPU | NVIDIA GPU recommended (tested on an RTX 2050, 4 GB; also runs on an RTX 3050, 6 GB, with the lighter world below). The forest is about 4.7 M triangles |
| Disk | About 20 GB for the Linux install plus about 1 GB for generated data |
| RAM | 16 GB recommended |

## Setup

> **Path note.** The scripts expect the project at `C:\gazebo\camo_assets` (that is `/mnt/c/gazebo/camo_assets` inside WSL).
> If you keep it somewhere else, replace that path in `env.sh`, `run_demo.bat` and the `scripts/*.sh` files
> (`grep -rl "/mnt/c/gazebo/camo_assets" . | xargs sed -i 's#/mnt/c/gazebo/camo_assets#/mnt/c/your/path#g'`).
> `run_demo.bat` starts the default WSL distro named `Ubuntu`; edit its `-d` option if yours is named differently.
>
> **Tested setup for this version:** Windows 11, WSL2 (Ubuntu 24.04), NVIDIA RTX 3050 6 GB laptop GPU.

1. **Install WSL2 + Ubuntu 24.04** (PowerShell): `wsl --install -d Ubuntu`, then create a user.
2. **Install ROS 2 + Gazebo** (inside Ubuntu): `bash scripts/00_install.sh`
   (it uses `sudo`; if your user has no sudo password set up, run it as root with `wsl -u root bash scripts/00_install.sh`).
   This is a large download (about 1,600 packages) and takes a while.
3. **Install the ML stack** (PyTorch + YOLO in `~/camo_venv`): `bash scripts/01_setup_ml.sh`
4. **Build the ROS package:** `bash scripts/02_build.sh` (build output goes to `~/camo_build` and `~/camo_install`)
5. **Get the assets** (CC0 textures and models from Poly Haven): `python3 scripts/fetch_assets.py`
   — or copy an existing `assets_src/` folder into the project root.
6. **Get the detector.** Either copy a trained `runs/camo_yolo/weights/best.pt`, or train one
   (see [Training your own detector](#training-your-own-detector)). Without weights the detector falls back to the baseline.

Line endings: the `.sh` files must use Unix (LF) line endings. If bash complains about `\r`, run
`sed -i 's/\r$//' scripts/*.sh env.sh`.

Behind a proxy (for example a college network)? Configure it **inside WSL** for apt, curl, wget and pip. If HTTPS
through the proxy hangs while HTTP works, lower the WSL MTU (`sudo ip link set dev eth0 mtu 1200`).

## Run the demo

Double-click `run_demo.bat`, or from a terminal:

```
run_demo.bat                 # YOLO detector, forest seed 42
run_demo.bat baseline        # classical colour-anomaly detector
run_demo.bat yolo 7          # YOLO on a different random forest (seed 7)
run_demo.bat yolo 42 false   # do not auto-start: the drone waits on the pad and you fly it yourself
```

It opens Gazebo (chase camera), the "Camouflage Detection – Drone Camera" video window and RViz. The mission takes
roughly 4 minutes of simulated time; a report prints at the end and is saved to `results/`.

### Flying the drone yourself

Click the **"Camouflage Detection – Drone Camera"** window (it needs keyboard focus) and use these keys (not case-sensitive):

| Key | Action | Key | Action |
|---|---|---|---|
| `W` / `S` | forward / back | `A` / `D` | strafe left / right |
| `R` / `F` | climb / descend | `Q` / `E` | yaw left / right |
| `Space` | stop and hover | `1` `2` `3` | speed 2 / 5 / 9 m/s |
| `M` | toggle MANUAL ↔ AUTO | `G` | start the autonomous mission |
| `H` | autonomous return to launch | `I` | show / hide the key list |

- Any movement key takes over from the autopilot (the status bar shows `MANUAL`). `M` hands control back and the search
  continues from the waypoint where you took over. Detection and target confirmation keep running while you fly.
- A key keeps its axis moving until you press the **opposite** key (that cancels it) or `Space`.
- Safety limits in `mission_node`: the drone hovers if the viewer stops sending commands (`manual_timeout`, 1 s), will not
  descend below 2 m above the ground (`manual_min_agl`) and cannot leave a ±110 m square (`manual_bound`).
- With `autostart:=false` (third argument of `run_demo.bat`) the drone sits on the pad: fly it manually, or press `G`
  for the autonomous search.
- Any ROS 2 node can fly it too: publish a body-frame `geometry_msgs/Twist` to `/camo/manual_cmd` (10 Hz) and a
  `std_msgs/String` (`manual`, `auto`, `start`, `rtl`) to `/camo/mode_cmd`.
- `scripts/test_manual.py` checks this logic without Gazebo (start `mission_node` with `-p autostart:=false` first).

Headless (no windows) run and comparison on the unseen forest:

```
bash scripts/05_mission_test.sh yolo 42     # one headless mission -> results/report_yolo_seed42.json
bash scripts/06_compare.sh 42               # YOLO then baseline, both reports printed
```

Launch file options (`ros2 launch camo_ros demo.launch.py ...`): `mode:=yolo|baseline`, `gui:=true|false`,
`rviz:=true|false`, `detector`, `viewer`, `autostart`, `conf:=0.35`.

To stop everything: `wsl --terminate Ubuntu` (or `wsl --shutdown`). Run only one demo at a time; overlapping runs
slow the machine down a lot.

## The forest world

`python3 scripts/gen_forest.py [--seed N] [--targets K] [--tree-spacing S] [--grass-step G]` (about 50 s) writes the
terrain, vegetation tiles, target models, `worlds/forest.sdf`, `worlds/targets.json` (ground truth) and
`worlds/world_info.json`.

**Lighter world for smaller GPUs.** `--tree-spacing` (default 5.2) and `--grass-step` (default 0.7) control vegetation
density; larger values give fewer trees and less grass. On the RTX 3050 laptop the demo runs more smoothly with:

```
python3 scripts/gen_forest.py --seed 42 --tree-spacing 8 --grass-step 1.4
```

This gives about 757 trees and 10,700 grass clumps instead of about 1,800 trees and 40,000 clumps, with the same
terrain and the same target positions for the same seed. If it is still slow, try `--tree-spacing 12 --grass-step 2`.
The detector was trained on the dense forest, so detection results on a lighter world can differ a little.
`run_demo.sh` only regenerates the world when the seed in `worlds/targets.json` differs from the requested seed, so
a world you generated with these options is kept.

- Vegetation is merged into 30 m tiles that share textures so Gazebo can run near real time.
- The same seed always reproduces the same forest; different seeds make new training and test worlds.
- Assets: `scripts/fetch_assets.py` downloads CC0 textures and models into `assets_src/` (not in git).
- The original savanna world (`gen_world.py`) is kept for comparison.

## Training your own detector

```
bash scripts/03_collect.sh 300 1 2 3 4 5 6      # 300 labelled frames from each of several forests
bash scripts/04_train.sh 60                     # fine-tune YOLOv8n, up to 60 epochs
```

- `dataset_node` flies the drone near random targets (altitude 22–36 m, 15% empty "negative" views) and saves JPEGs plus
  YOLO labels into `dataset/` (85% train, 15% validation).
- Classes (from `config/classes.json`, the single place to edit them): `0 person`, `1 jeep`, `2 tank`, `3 tent`, `4 netting`.
  Camouflaged and plain people share a class, painted and netted vehicles share their vehicle class, and the decoy animals have
  no class at all (they appear in the images as unlabelled background).
- The Gazebo label id written into each model is the class id plus one. Changing the class list means regenerating
  the world (`gen_forest.py`), recollecting data and retraining.
- Training uses `yolov8n.pt` as the starting point (downloaded on first run), image size 800, batch 8, flip and
  mosaic augmentation, and writes weights and charts to `runs/camo_yolo/`.
- Keep a forest seed out of training (the demo uses seed 42) so the evaluation stays honest.

## Mission parameters

Set as ROS parameters on `mission_node` (defaults in `src/camo_ros/camo_ros/mission_node.py`):

| Parameter | Default | Meaning |
|---|---|---|
| `altitude_agl` | 28.0 m | Height above ground (clears the roughly 20 m canopy) |
| `speed` | 6.0 m/s | Cruise speed |
| `lane_spacing` | 22.0 m | Distance between search lanes (7 lanes, 14 waypoints) |
| `area` | 75.0 m | Half-size of the square search area |
| `min_conf` | 0.45 | Minimum detection score used by the mission |
| `confirm_frames` | 4 | Consistent detections needed to confirm a target |
| `dedupe_radius` | 5.0 m | Ignore detections this close to confirmed targets |
| `match_radius` | 6.0 m | Max error for a true positive when scoring |

The detector node has its own threshold, `conf` (0.35), `imgsz` (800) and `weights` (default `runs/camo_yolo/weights/best.pt`).

## Project layout

```
README.md, DEMO_SCRIPT.md        this file; 6-minute viva demo script
Camouflage_Detection_Project_Guide.pdf   detailed study guide
run_demo.bat                     Windows launcher
env.sh                           ROS 2 / Gazebo / GPU environment (sourced by the scripts)
config/camo.rviz                 RViz layout
config/classes.json              the class list shared by the world generator, ROS nodes and training
src/camo_ros/                    ROS 2 package: detector_node, mission_node, viewer_node, dataset_node, launch file
scripts/                         install, world generators, data collection, training, tests, preview tools
scripts/military_assets.py       tank, camouflage netting and netted-vehicle models (new)
src/camo_ros/camo_ros/scoring.py per-class scoring and confusion matrix, no ROS needed (new)
models/                          drone and target models (generated forest tiles are not in git)
worlds/                          forest.sdf, targets.json (ground truth), world_info.json
dataset/  runs/  results/        generated: training data, weights and charts, mission reports (not in git)
assets_src/                      downloaded Poly Haven textures and models (not in git)
```

## Troubleshooting

| Symptom | Fix |
|---|---|
| `invalid option` / `$'\r'` errors in scripts | Convert line endings: `sed -i 's/\r$//' scripts/*.sh env.sh` |
| `/mnt/c/gazebo/camo_assets: No such file` | The project is not at `C:\gazebo\camo_assets`; fix the paths (see the Setup path note) |
| `sudo: a password is required` while installing | Run the installer as root: `wsl -u root bash scripts/00_install.sh` |
| Gazebo crashes at start with a stack trace in `libd3d12` | Rare first-start crash with the GPU driver. Run `wsl --shutdown` and start again. As a fallback set `GALLIUM_DRIVER=llvmpipe` in `env.sh` (software rendering, slow) |
| Several Gazebo / RViz processes pile up after stopping | Stop with `wsl --shutdown`; `pkill -f` from inside WSL can miss processes renamed to `gz sim server` / `gz sim gui` |
| Git Bash mangles `/mnt/c/...` paths passed to `wsl` | Run those commands from PowerShell or cmd instead |
| Detector says "weights missing -> falling back to baseline" | Provide or train `runs/camo_yolo/weights/best.pt` |
| Downloads hang inside WSL | Configure the proxy in WSL; try `mtu 1200` |
| Gazebo or the demo is slow | Plug in, set Windows to Best performance, set `wsl.exe` and `wslg.exe` to High performance in Settings → Graphics, close RViz and other heavy apps, keep the Gazebo window small |
| No windows appear | Check WSLg: `echo $DISPLAY` should print `:0` inside WSL |
| First training run cannot download `yolov8n.pt` | Check the network or proxy; place the file in the working directory |

## Limitations and future work
- **It is a simulation.** A detector trained only on Gazebo renders will usually do worse on real photographs (sim-to-real gap).
- **The drone has no real flight dynamics** (gravity off, velocity-controlled, never tilts); the geolocation assumes a level camera.
- **Single test world:** the headline numbers come from one unseen forest with eight labelled targets and two decoys.
- Scoring matches by position first and reports class correctness separately; the tank, net and netted models are procedural
  low-polygon shapes with generated camouflage textures, not scanned vehicles.
- Future work: thermal and multispectral cameras, PX4 software-in-the-loop flight, more varied training worlds,
  testing on real aerial data, a bigger model and a tracker, adaptive search that circles suspicious spots.

## Credits and licences
- **Original project:** the code, world generator, detector pipeline and results were written by Shourya Prajapati and
  Krishna Mittal (see the commit history). This repository is a copy that was set up and adapted on a different
  machine; the changes in that copy were the path updates, the `--tree-spacing` / `--grass-step` density options,
  and the setup and troubleshooting notes above.
- **This version (camouflaged military assets):** adds the tank, netting and netted-vehicle models, five trained classes
  with decoy animals, the shared class file, confidence-weighted class voting and per-class scoring with a confusion matrix.
- Ground, bark, grass, fern, shrub and rock assets: [Poly Haven](https://polyhaven.com), **CC0**.
- Detection model: [Ultralytics YOLOv8](https://github.com/ultralytics/ultralytics) (AGPL-3.0; check its terms before any
  commercial use).
- Built with [ROS 2 Jazzy](https://docs.ros.org/en/jazzy/) and [Gazebo Harmonic](https://gazebosim.org/).
- The `camo_ros` package declares an MIT licence in `package.xml`.
