cmake_minimum_required(VERSION 3.0.2)
project(ros1_carla_demo)

find_package(catkin REQUIRED COMPONENTS
  rospy
  std_msgs
  geometry_msgs
  nav_msgs
  sensor_msgs
  carla_msgs
)

catkin_package()

catkin_install_python(PROGRAMS
  scripts/keyboard_teleop.py
  scripts/vehicle_control_publisher.py
  scripts/spectator_follow.py
  scripts/digital_twin_logger.py
  scripts/functional_verifier.py
  scripts/automated_test_runner.py
  scripts/carla_sim_reset.py
  scripts/maneuver_executor.py
  DESTINATION ${CATKIN_PACKAGE_BIN_DESTINATION}
)
