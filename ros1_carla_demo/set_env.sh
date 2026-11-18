#!/usr/bin/env bash
# Source ROS 1 Noetic + CARLA ROS Bridge Environment
# Self-contained setup for ~/Downloads/IUP26_SV/ros1_carla_demo

DEMO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# 1. Source ROS 1 Noetic
if [ -f "/opt/ros/noetic/setup.bash" ]; then
    source "/opt/ros/noetic/setup.bash"
else
    echo "ERROR: /opt/ros/noetic/setup.bash not found!"
    return 1 2>/dev/null || exit 1
fi

# 2. Source CARLA ROS Bridge workspace
if [ -f "/home/slam/carla-ros-bridge/catkin_ws/devel/setup.bash" ]; then
    source "/home/slam/carla-ros-bridge/catkin_ws/devel/setup.bash"
else
    echo "ERROR: /home/slam/carla-ros-bridge/catkin_ws/devel/setup.bash not found!"
    return 1 2>/dev/null || exit 1
fi

# 3. Add this demo directory to ROS package path
export ROS_PACKAGE_PATH="${DEMO_DIR}:${ROS_PACKAGE_PATH}"

# 4. Set CARLA root & Python API
export CARLA_ROOT="/home/slam/carla"
CARLA_EGG="${CARLA_ROOT}/PythonAPI/carla/dist/carla-0.9.14-py3.7-linux-x86_64.egg"

if [ -f "$CARLA_EGG" ]; then
    export PYTHONPATH="${CARLA_EGG}:${CARLA_ROOT}/PythonAPI/carla:${PYTHONPATH}"
else
    echo "WARNING: CARLA egg not found at $CARLA_EGG"
fi

# 5. Prepend Python 3 shim to ensure roslaunch scripts with #!/usr/bin/env python use Python 3
export PATH="${DEMO_DIR}/bin:${PATH}"

echo "========================================================"
echo "CARLA + ROS 1 Noetic environment activated successfully!"
echo "ROS_DISTRO   : $ROS_DISTRO"
echo "CARLA_ROOT   : $CARLA_ROOT"
echo "Python       : $(which python) ($(python --version 2>&1))"
echo "Demo Package : $(rospack find ros1_carla_demo 2>/dev/null || echo "$DEMO_DIR")"
echo "========================================================"
