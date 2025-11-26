#!/bin/bash

set -e
AVP_IP=${AVP_IP:-192.168.68.61}

# Setup environment when running commands automatically in the container
export PYTHONPATH=:/usr/local/lib

source /opt/ros/humble/setup.bash
# Setup environment when running commands manually after exec in the container
echo "export PYTHONPATH=:/usr/local/lib" >>~/.bashrc
echo "source /opt/ros/humble/setup.bash" >>~/.bashrc
# Set protobuf environment variable for compatibility
export PROTOCOL_BUFFERS_PYTHON_IMPLEMENTATION=python
echo "Set PROTOCOL_BUFFERS_PYTHON_IMPLEMENTATION=python for compatibility"

# Tuning DDS for large messages
echo "Tuning DDS for large messages"
sudo sysctl -w net.core.rmem_max=2147483647
sudo sysctl -w net.ipv4.ipfrag_high_thresh=134217728
sudo sysctl -w net.ipv4.ipfrag_time=3

# For debugging
sleep infinity

python3 tracking_streamer_reporter/tracking_datas_publisher.py --avp-ip ${AVP_IP}

