"""Example node: publish each key from s.latest to its own ROS2 topic.

Topics created: avp/<key>

Matrices (numpy arrays) -> std_msgs/Float32MultiArray
Scalars (float/int)     -> std_msgs/Float32

Run this script directly. It will connect to the VisionPro streamer (by IP),
start a background ROS2 node, and publish each `s.latest` update once.
"""

import time
import os

from avp_stream.streamer import VisionProStreamer
from ros_matrix_publisher import RosMatrixPublisher


def main():
    # change this IP to your Vision Pro device IP or set AVP_IP env var
    # avp_ip = os.environ.get('AVP_IP', '10.1.131.204')
    avp_ip = os.environ.get('AVP_IP', '10.1.130.47')

    print(f"Connecting to VisionProStreamer at {avp_ip}...")
    s = VisionProStreamer(ip=avp_ip, record=False)

    pub = RosMatrixPublisher(node_name='avp_matrix_publisher')
    pub.start()
    print("ROS publisher started. Publishing avp/<key> topics when new frames arrive.")

    last_ref = None
    try:
        while True:
            r = s.latest
            # publish only when latest reference changes
            if r is not None and r is not last_ref:
                pub.publish(r)
                last_ref = r
            time.sleep(0.005)
    except KeyboardInterrupt:
        print("Stopping by user")
    finally:
        pub.stop()


if __name__ == '__main__':
    main()