# Digital Twin Functional Verification Report

**Execution Timestamp:** `2026-11-18T11:00:20Z`  
**Project:** Digital Twin Assisted Validation Framework for Autonomous Vehicle Functional Verification  
**Environment:** CARLA 0.9.14 | ROS 1 Noetic | Ubuntu 20.04  

## Summary Overview

| Metric | Count | Ratio |
| :--- | :---: | :---: |
| **Total Checks** | `38` | 100% |
| **Passed (Verified)** | `34` | 89.5% |
| **Failed** | `0` | 0.0% |
| **Not Run (Pending Live Sim)** | `4` | 10.5% |

## Detailed Results Table

| Test ID | Requirement / Check | Category | Status | Observed Value | Threshold |
| :--- | :--- | :--- | :---: | :--- | :--- |
| `STATIC_SYNTAX_AUTOMATED_TEST_RUNNER` | Syntax Compilation: automated_test_runner.py | `STATIC_CHECK` | **PASSED** | `Exit Code 0` | `Exit Code == 0 (Valid Bytecode)` |
| `STATIC_SYNTAX_BUILD_PRESENTATION` | Syntax Compilation: build_presentation.py | `STATIC_CHECK` | **PASSED** | `Exit Code 0` | `Exit Code == 0 (Valid Bytecode)` |
| `STATIC_SYNTAX_CARLA_SIM_RESET` | Syntax Compilation: carla_sim_reset.py | `STATIC_CHECK` | **PASSED** | `Exit Code 0` | `Exit Code == 0 (Valid Bytecode)` |
| `STATIC_SYNTAX_DIGITAL_TWIN_LOGGER` | Syntax Compilation: digital_twin_logger.py | `STATIC_CHECK` | **PASSED** | `Exit Code 0` | `Exit Code == 0 (Valid Bytecode)` |
| `STATIC_SYNTAX_FUNCTIONAL_VERIFIER` | Syntax Compilation: functional_verifier.py | `STATIC_CHECK` | **PASSED** | `Exit Code 0` | `Exit Code == 0 (Valid Bytecode)` |
| `STATIC_SYNTAX_GENERATE_FIGURES` | Syntax Compilation: generate_figures.py | `STATIC_CHECK` | **PASSED** | `Exit Code 0` | `Exit Code == 0 (Valid Bytecode)` |
| `STATIC_SYNTAX_KEYBOARD_TELEOP` | Syntax Compilation: keyboard_teleop.py | `STATIC_CHECK` | **PASSED** | `Exit Code 0` | `Exit Code == 0 (Valid Bytecode)` |
| `STATIC_SYNTAX_MANEUVER_EXECUTOR` | Syntax Compilation: maneuver_executor.py | `STATIC_CHECK` | **PASSED** | `Exit Code 0` | `Exit Code == 0 (Valid Bytecode)` |
| `STATIC_SYNTAX_MANEUVER_EXECUTOR_BACKUP` | Syntax Compilation: maneuver_executor_backup.py | `STATIC_CHECK` | **PASSED** | `Exit Code 0` | `Exit Code == 0 (Valid Bytecode)` |
| `STATIC_SYNTAX_SPECTATOR_FOLLOW` | Syntax Compilation: spectator_follow.py | `STATIC_CHECK` | **PASSED** | `Exit Code 0` | `Exit Code == 0 (Valid Bytecode)` |
| `STATIC_SYNTAX_VEHICLE_CONTROL_PUBLISHER` | Syntax Compilation: vehicle_control_publisher.py | `STATIC_CHECK` | **PASSED** | `Exit Code 0` | `Exit Code == 0 (Valid Bytecode)` |
| `STATIC_CFG_EGO_VEHICLE` | Ego Vehicle JSON Config Schema | `STATIC_CHECK` | **PASSED** | `3 actors defined, vehicle present: True` | `Valid JSON, objects >= 2, vehicle.* present` |
| `STATIC_XML_CARLA_BRIDGE` | Launch XML Validation: carla_bridge.launch | `STATIC_CHECK` | **PASSED** | `XML Well-Formed` | `Well-formed XML document` |
| `STATIC_XML_CARLA_DEMO` | Launch XML Validation: carla_demo.launch | `STATIC_CHECK` | **PASSED** | `XML Well-Formed` | `Well-formed XML document` |
| `STATIC_XML_SPAWN_EGO_VEHICLE` | Launch XML Validation: spawn_ego_vehicle.launch | `STATIC_CHECK` | **PASSED** | `XML Well-Formed` | `Well-formed XML document` |
| `UNIT_SUITE_ALL` | Verifier & Logger Unit Test Suite | `UNIT_TEST` | **PASSED** | `All assertions PASSED` | `Exit code == 0 (All assertions pass)` |
| `REQ_INT_01` | Data Integrity & Monotonicity | `INTEGRITY` | **PASSED** | `NaNs: 0, Time Reversals: 0` | `NaNs == 0, Time Reversals == 0` |
| `REQ_SENS_VEHI` | Sensor Rate: vehicle_status | `SENSOR_HEALTH` | **PASSED** | `20.2 Hz` | `>= 10.0 Hz` |
| `REQ_SENS_ODOM` | Sensor Rate: odometry | `SENSOR_HEALTH` | **PASSED** | `20.2 Hz` | `>= 15.0 Hz` |
| `REQ_SENS_SPEE` | Sensor Rate: speedometer | `SENSOR_HEALTH` | **PASSED** | `20.2 Hz` | `>= 10.0 Hz` |
| `REQ_SENS_IMU` | Sensor Rate: imu | `SENSOR_HEALTH` | **PASSED** | `20.2 Hz` | `>= 15.0 Hz` |
| `REQ_SENS_GNSS` | Sensor Rate: gnss | `SENSOR_HEALTH` | **PASSED** | `20.2 Hz` | `>= 1.0 Hz` |
| `REQ_ACC_01` | Forward Throttle Acceleration Response | `VEHICLE_DYNAMICS` | **PASSED** | `Gain: 8.9 km/h, Delay: 0.20 s` | `Gain >= 4.0 km/h, Delay <= 0.60 s` |
| `REQ_BRK_01` | Service Braking Deceleration & Stop | `SAFETY_CRITICAL` | **PASSED** | `Time: 0.35 s, Dist: 0.7 m` | `Time <= 4.0 s, Dist <= 16.0 m` |
| `REQ_ESTOP_01` | Emergency Stop Arrest & Handbrake Lock | `SAFETY_CRITICAL` | **PASSED** | `Stop: 0.35 s, Dist: 0.7 m, Handbrake: True` | `Time <= 3.0 s, Dist <= 12.0 m, Handbrake == True` |
| `REQ_REV_01` | Reverse Transmission Response | `VEHICLE_DYNAMICS` | **PASSED** | `Max Reverse: 2.8 km/h` | `>= 1.5 km/h` |
| `REQ_ODO_01` | Odometry Kinematic Consistency | `INTEGRITY` | **PASSED** | `Error: 9.9% (Disp: 3.5 m, Int: 3.9 m)` | `Error <= 20.0%` |
| `REQ_INT_01` | Data Integrity & Monotonicity | `INTEGRITY` | **PASSED** | `NaNs: 0, Time Reversals: 0` | `NaNs == 0, Time Reversals == 0` |
| `REQ_SENS_VEHI` | Sensor Rate: vehicle_status | `SENSOR_HEALTH` | **PASSED** | `20.6 Hz` | `>= 10.0 Hz` |
| `REQ_SENS_ODOM` | Sensor Rate: odometry | `SENSOR_HEALTH` | **PASSED** | `20.6 Hz` | `>= 15.0 Hz` |
| `REQ_SENS_SPEE` | Sensor Rate: speedometer | `SENSOR_HEALTH` | **PASSED** | `20.6 Hz` | `>= 10.0 Hz` |
| `REQ_SENS_IMU` | Sensor Rate: imu | `SENSOR_HEALTH` | **PASSED** | `20.6 Hz` | `>= 15.0 Hz` |
| `REQ_SENS_GNSS` | Sensor Rate: gnss | `SENSOR_HEALTH` | **PASSED** | `20.6 Hz` | `>= 1.0 Hz` |
| `REQ_ACC_01` | Forward Throttle Acceleration Response | `VEHICLE_DYNAMICS` | **NOT RUN** | `No throttle command` | `Speed gain >= 4.0 km/h` |
| `REQ_BRK_01` | Service Braking Deceleration & Stop | `SAFETY_CRITICAL` | **NOT RUN** | `No braking from speed` | `Stop time <= 4.0 s, distance <= 16.0 m` |
| `REQ_ESTOP_01` | Emergency Stop Arrest & Handbrake Lock | `SAFETY_CRITICAL` | **NOT RUN** | `No emergency stop cmd` | `Time <= 3.0 s, Handbrake == True` |
| `REQ_REV_01` | Reverse Transmission Response | `VEHICLE_DYNAMICS` | **NOT RUN** | `No reverse throttle` | `Reverse speed >= 1.5 km/h (negative vel_x)` |
| `REQ_ODO_01` | Odometry Kinematic Consistency | `INTEGRITY` | **PASSED** | `Stationary (0.0 m)` | `Error <= 20.0%` |

---
*Report generated automatically by `automated_test_runner.py`.*