# Viva demo script (~6 min)
1. **Problem (30 s):** camouflaged soldiers, jeeps, tanks and tents, and the nets that hide them, are hard to spot and harder to tell apart from the air.
2. **Show the world (45 s):** Gazebo overview — hilly forest (~1,800 trees: oak, birch, spruce), meadows,
   stream and trail, photo-scanned ground textures. Mention 11 hidden objects in 5 classes: soldiers
   (one in a ghillie suit), painted and netted jeeps, painted and netted tanks, a tent and a stand-alone camouflage net,
   plus a deer and a bear as decoys.
3. **Run:** double-click `run_demo.bat`. Explain the three windows while the drone takes off:
   Gazebo chase-cam, annotated camera feed, RViz (yellow path, red spheres = confirmed targets).
4. **While it flies (2–3 min):** pipeline = Gazebo sensors → ros_gz_bridge → YOLO node → mission node.
   Point out: a target is only reported after 4 consistent frames; position comes from ray-casting the box
   onto the terrain heightmap.
5. **Report:** read the mission report (located / right class / false alarms, per-class table, confusion matrix).
6. **Contrast (1 min):** show `results/mission_summary.md` from your own run on the unseen forest (fill in your real numbers;
   point at the confusion matrix: where are netted tanks confused with the empty net?).
   `run_demo.bat baseline` shows why a classical colour-anomaly detector fails on camouflage (it cannot name classes at all).
7. **Limitations + future work:** real-data transfer, thermal/multispectral cameras, real PX4 flight dynamics.
Backup: if Gazebo is slow, run `run_demo.bat` once beforehand and show `results/mission_report.json`.
