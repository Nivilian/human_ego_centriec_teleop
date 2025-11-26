
# tracking_streamer_visualizer — short README

## Overview
```bash
#enter the repo
cd human_ego_centriec
```

- remember set a random number/ID for ros domain, like 24 or 42 whatever, just keep different with your colleagues.
```bash
ROS_DOMAIN_ID = XX
```
### In plot_tracking.py (line 15)
 1. IP need to be updated for new PC or AVP, it will be demonstrated on the start page of Tracking Streamer in AVP.

### Main Workflows
 1. open3d_visualizer.py — small Open3D visualizer for N points (spheres + arrows). This demo is only for test the visualizer software, not related to other part.
```bash
# To run visualizer demo
python3 tracking_streamer_reporter/open3d_visualizer.py
```
 2. ros_matrix_publisher.py + tracking_datas_publisher.py — publish frames to ROS2 topics `avp/<key>` (headless). 
```bash
# Activate the AVP-Tracking Streamer first. AVP-IP need to be updated for new PC or AVP, it will be demonstrated on the start page of Tracking Streamer in AVP, and then press the 'start' button in AVP-Tracking Streamer, and then run this code
python3 tracking_streamer_reporter/tracking_datas_publisher.py --avp-ip xx.x.xxx.xxx
```
 3. plot_tracking.py — example that fetches frames from VisionProStreamer and updates the visualizer.

```bash
# Activate the AVP-Tracking Streamer first. and this code second
python3 tracking_streamer_reporter/plot_tracking.py
```

## Data format (what the streamer returns)
- `r = s.latest` is a dict. Keys used by examples:
  - `head`: np.ndarray, shape (1,4,4), measured from ground frame
  - `left_wrist`, `right_wrist`: np.ndarray, shape (1,4,4), measured from ground frame
  - `left_fingers`, `right_fingers`: np.ndarray, shape (25,4,4), measured from right wrist frame, before plot, need to transform to worl coordinate
  - `left_pinch_distance`, `right_pinch_distance` : float, distance between right index tip and thumb tip 
  - `left_wrist_roll`, `right_wrist_roll`: float, rotation angle of your wrist around your arm axis


