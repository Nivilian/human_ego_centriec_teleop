FROM ros:humble-ros-base AS deps

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONUNBUFFERED=1

ARG PIP_INDEX_URL=https://pypi.org/simple
ARG PIP_EXTRA_INDEX_URL=https://pypi.org/simple
ARG PIP_TRUSTED_HOST=pypi.org

RUN apt-get update \
    && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
    curl \
    dirmngr \
    gnupg2 \
    libgmp-dev \
    lsb-release \
    lsof \
    openssh-client \
    sudo \
    x11-apps \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
    libeigen3-dev libignition-gazebo6-dev libpoco-dev \
    python3-pip python3-vcstool \
    ros-humble-joint-state-publisher \
    ros-humble-plotjuggler-ros \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

RUN apt-get update && apt-get install -y --no-install-recommends \
    libopenblas-dev libatlas-base-dev liblapack-dev gfortran \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

ENV ROS_DOMAIN_ID=123

RUN python3 -m pip install --no-cache-dir -U pip setuptools wheel

RUN python3 -m pip install --no-cache-dir numpy scipy scikit-learn pyquaternion open3d \
    avp_stream

RUN python3 -c "import numpy, scipy, sklearn, open3d; print('all packages installed successfully')"

WORKDIR /workspace
SHELL ["/bin/bash", "-c"]

COPY ./tracking_streamer_reporter /workspace/tracking_streamer_reporter

RUN source /opt/ros/humble/setup.bash && echo "ROS env OK" 

COPY entrypoint.sh entrypoint.sh
RUN chmod +x entrypoint.sh
CMD ["./entrypoint.sh"]