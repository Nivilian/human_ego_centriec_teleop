#!/usr/bin/env python3
"""
Simple tracking data publisher.
Reads frames from VisionProStreamer and publishes them via RosMatrixPublisher.
This file intentionally contains no visualization (Open3D) code.

Usage:
    # run with default IP
    python3 tracking_streamer_reporter/tracking_datas_publisher.py

    # specify AVP IP and options
    python3 tracking_streamer_reporter/tracking_datas_publisher.py --avp-ip 10.1.130.47 --record --interval 0.01

Note: run this from an environment with ROS2 available (source /opt/ros/humble/setup.bash
or run inside the ROS-enabled container) so that `rclpy` is importable.
"""

import time
import argparse
from typing import Optional

from avp_stream import VisionProStreamer
from ros_matrix_publisher import RosMatrixPublisher


def run(avp_ip: str = "10.1.130.47", record: bool = True, poll_interval: float = 0.005):
    """Start streaming from AVP and publish matrices to ROS topics.

    Publishes one topic per key in each frame with name `avp/<key>` using RosMatrixPublisher.
    """
    streamer = VisionProStreamer(ip=avp_ip, record=record)
    publisher = RosMatrixPublisher(node_name="avp_matrix_publisher")

    try:
        publisher.start()
        print("ROS publisher started. Publishing avp/<key> topics when new frames arrive.")

        last_frame = None
        while True:
            frame = streamer.latest
            if frame is not None and frame is not last_frame:
                try:
                    publisher.publish(frame)
                except Exception as e:
                    # log to stdout; do not crash the loop
                    print(f"Failed to publish frame: {e}")
                last_frame = frame
            time.sleep(poll_interval)

    except KeyboardInterrupt:
        print("Interrupted by user: stopping publisher")
    finally:
        try:
            publisher.stop()
        except Exception:
            pass
        print("Publisher stopped")


def _parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Publish AVP tracking frames to ROS topics (no visualization)")
    # p.add_argument("--avp-ip", default="10.1.131.105", help="IP address of the AVP/VisionPro streamer")
    p.add_argument("--avp-ip", default="192.168.68.61", help="IP address of the AVP/VisionPro streamer")
    p.add_argument("--no-record", dest="record", action="store_false", help="Do not record on the streamer")
    p.add_argument("--interval", type=float, default=0.005, help="Polling interval between frames (seconds)")
    return p.parse_args()


if __name__ == "__main__":
    args = _parse_args()
    run(avp_ip=args.avp_ip, record=args.record, poll_interval=args.interval)
