# Digital Twin Assisted Validation Framework for Autonomous Vehicle Functional Verification
### CARLA 0.9.14 + ROS 1 Noetic Simulation Environment

This package provides an end-to-end simulation-based digital twin validation and functional verification framework for an autonomous vehicle (Tesla Model 3 ego vehicle) in **CARLA 0.9.14** using **ROS 1 Noetic** on Ubuntu 20.04.

---

## Architecture Overview

```
                      +-----------------------------+
                      |    CARLA 0.9.14 Server      |
                      | (CarlaUE4.sh on Port 2000)  |
                      +--------------+--------------+
                                     ^
                                     | (TCP RPC / Python API)
                                     v
                      +-----------------------------+
                      |       CARLA ROS Bridge      |
                      |      (carla_ros_bridge)     |
                      +--------------+--------------+
                                     ^
                                     | ROS Topics & Services
                                     v
+--------------------------------------------------------------------------------+
|                                ROS 1 Ecosystem                                 |
|                                                                                |
|  Control:   /carla/ego_vehicle/vehicle_control_cmd (CarlaEgoVehicleControl)   |
|  Telemetry: /carla/ego_vehicle/vehicle_status     (CarlaEgoVehicleStatus)    |
|  Odometry:  /carla/ego_vehicle/odometry           (Odometry)                  |
|  Sensors:   /carla/ego_vehicle/speedometer, imu, gnss, rgb_front, lidar       |
|                                                                                |
|  +--------------------------------+      +----------------------------------+  |
|  |       Manual / Teleop          |      |    Digital Twin Logger &         |  |
|  |      keyboard_teleop.py        |      |    Automated Verification        |  |
|  |      [W] Drive  [S] Brake/Rev  |      |    - digital_twin_logger.py      |  |
|  |      [SPACE] Emergency Stop    |      |    - functional_verifier.py      |  |
|  |      spectator_follow.py       |      |    - automated_test_runner.py    |  |
|  +--------------------------------+      +----------------------------------+  |
+--------------------------------------------------------------------------------+
```

---

## Directory Layout

```
~/Downloads/IUP26_SV/ros1_carla_demo/
├── README.md                      # This comprehensive guide
├── set_env.sh                     # Environment activation script
├── package.xml                    # ROS 1 package manifest
├── CMakeLists.txt                 # ROS 1 CMake build definition
├── bin/
│   ├── python                     # Python 3 shim for shebang resolution
│   └── python3                    # Python 3.8 shim pointing to /usr/bin/python3
├── config/
│   ├── ego_vehicle.json           # Vehicle & attached sensors definition
│   └── verification_config.yaml   # Configurable requirements, thresholds & test criteria
├── data/
│   └── logs/                      # Timestamped digital twin logs (CSV & JSON)
├── reports/                       # Generated verification test reports (JSON & MD)
│   ├── final_validation_report.md # Executive final validation report
│   └── final_validation_report.json
├── launch/
│   ├── carla_bridge.launch        # Starts CARLA ROS Bridge node
│   ├── spawn_ego_vehicle.launch   # Spawns ego_vehicle from JSON config
│   └── carla_demo.launch          # Combined launch (bridge + ego vehicle spawner)
├── scripts/
│   ├── automated_test_runner.py   # Test runner (static, unit, replay & live verification)
│   ├── carla_sim_reset.py         # Simulator reset, unpause & ROS node cleanup utility
│   ├── digital_twin_logger.py     # High-rate synchronized telemetry data logger
│   ├── functional_verifier.py     # Requirement evaluation & verification engine
│   ├── keyboard_teleop.py         # Real-time ASCII HUD keyboard driving controller
│   ├── maneuver_executor.py       # Automated dynamic maneuver test executor (4 maneuvers)
│   ├── spectator_follow.py        # Third-person chase camera follow utility
│   └── vehicle_control_publisher.py # Modular scripted vehicle control publisher
└── tests/
    └── test_verification_suite.py # Unit tests for verifier algorithms & telemetry handlers
```

---

## Prerequisites & Environment Activation

Always source the self-contained environment script before running any ROS or Python commands:

```bash
source ~/Downloads/IUP26_SV/ros1_carla_demo/set_env.sh
```

This sets:
- ROS Noetic environment (`/opt/ros/noetic/setup.bash`).
- CARLA ROS Bridge Catkin workspace (`/home/slam/carla-ros-bridge/catkin_ws/devel/setup.bash`).
- CARLA 0.9.14 Python API egg in `PYTHONPATH`.
- Python 3.8 path shims in `ros1_carla_demo/bin`.

---

## Execution Sequence (Step-by-Step)

To run the full simulation and verification framework, open **4 terminal windows** (e.g., using Terminator or separate tabs):

### Terminal 1: Launch CARLA Simulator Server

Run CARLA using OpenGL or Low quality for optimal frame rates and GPU stability:

```bash
cd /home/slam/carla
./CarlaUE4.sh -quality-level=Low
```
*(Keep this terminal open while running tests).*

### Terminal 2: Run ROS Core & Simulator Reset

```bash
source ~/Downloads/IUP26_SV/ros1_carla_demo/set_env.sh

# If recovering from a previous freeze or stale run, run:
python3 scripts/carla_sim_reset.py

# Launch ROS master
roscore
```
*(Keep this terminal open).*

### Terminal 3: Start Combined Bridge & Vehicle Spawner

Do **not** launch `spawn_ego_vehicle.launch` standalone; launch the combined demo file:

```bash
source ~/Downloads/IUP26_SV/ros1_carla_demo/set_env.sh
roslaunch ros1_carla_demo carla_demo.launch
```
*Wait until the bridge outputs:*
```text
[INFO] ... synchronous_mode: True
[INFO] ... Object (type='vehicle.tesla.model3', id='ego_vehicle') spawned successfully as <ID>.
[INFO] ... All objects spawned.
```
*(Keep this terminal open to keep the bridge connected and the vehicle alive in simulation).*

### Terminal 4: Driving & Automated Verification

In your fourth terminal, you can drive the vehicle or run verification:

#### A. Interactive Keyboard Driving & Chase Camera
```bash
source ~/Downloads/IUP26_SV/ros1_carla_demo/set_env.sh

# Run chase camera in background so CARLA window tracks the Tesla:
python3 scripts/spectator_follow.py &

# Launch interactive keyboard controller:
python3 scripts/keyboard_teleop.py
```

#### B. Log Digital Twin Telemetry
```bash
source ~/Downloads/IUP26_SV/ros1_carla_demo/set_env.sh

# Record 10 seconds of vehicle state and sensor data to data/logs/:
python3 scripts/digital_twin_logger.py --duration 10.0 --rate 20.0
```

#### C. Run Automated Functional Verification
```bash
source ~/Downloads/IUP26_SV/ros1_carla_demo/set_env.sh

# Run all checks (Static checks, Unit tests, and Live simulation checks):
python3 scripts/automated_test_runner.py --mode all

# Or run offline static and unit tests only:
python3 scripts/automated_test_runner.py --mode unit
```

---

## Functional Verification Requirements & Criteria

The verification engine ([`functional_verifier.py`](scripts/functional_verifier.py)) checks recorded telemetry against the requirements defined in [`config/verification_config.yaml`](config/verification_config.yaml):

| Test ID | Requirement Name | Threshold Criteria | Category |
| :--- | :--- | :--- | :--- |
| `REQ_SENS_ODOM` | Odometry Rate | $\ge 15.0\text{ Hz}$ update frequency | SENSOR_HEALTH |
| `REQ_SENS_STAT` | Vehicle Status Rate | $\ge 10.0\text{ Hz}$ update frequency | SENSOR_HEALTH |
| `REQ_SENS_IMU` | IMU Sample Rate | $\ge 15.0\text{ Hz}$ update frequency | SENSOR_HEALTH |
| `REQ_SENS_SPEE` | Speedometer Rate | $\ge 10.0\text{ Hz}$ update frequency | SENSOR_HEALTH |
| `REQ_SENS_GNSS` | GNSS Update Rate | $\ge 1.0\text{ Hz}$ update frequency | SENSOR_HEALTH |
| `REQ_INT_01` | Data Integrity | No NaNs, No Infs, monotonic timestamps | INTEGRITY |
| `REQ_ACC_01` | Forward Acceleration | Speed gain $\ge 4.0\text{ km/h}$, latency $\le 0.6\text{ s}$ | VEHICLE_DYNAMICS |
| `REQ_BRK_01` | Service Braking | Stop time $\le 4.0\text{ s}$, distance $\le 16.0\text{ m}$ from $v \ge 8\text{ km/h}$ | SAFETY_CRITICAL |
| `REQ_ESTOP_01` | Emergency Stop | Stop time $\le 3.0\text{ s}$, distance $\le 12.0\text{ m}$, handbrake engaged | SAFETY_CRITICAL |
| `REQ_REV_01` | Reverse Transmission | Negative $v_x$, reverse speed $\ge 1.5\text{ km/h}$ | VEHICLE_DYNAMICS |
| `REQ_ODO_01` | Odometry Kinematics | Integrated speed vs displacement error $\le 20.0\%$ | INTEGRITY |

---

## Keyboard Controls & Teleop HUD

| Key | Action | Description |
| :--- | :--- | :--- |
| **`W` / `Up`** | **Forward Throttle** | Increases throttle (`+0.1`). Releases handbrake and service brake. Brakes if reversing. |
| **`S` / `Down`** | **Brake / Reverse** | In forward: cuts throttle and applies brake (`+0.2`). When stopped: shifts to reverse. |
| **`A` / `Left`** | **Steer Left** | Decreases steer angle (`-0.05`) down to `-1.0`. |
| **`D` / `Right`** | **Steer Right** | Increases steer angle (`+0.05`) up to `+1.0`. |
| **`SPACE`** | **Emergency Stop** | Throttle `0.0`, Brake `1.0`, Steer `0.0`, Handbrake `True`. |
| **`C`** | **Center Steer** | Resets steering angle to `0.0`. |
| **`R`** | **Toggle Reverse** | Explicitly toggles forward / reverse transmission gear. |
| **`H`** | **Toggle Handbrake** | Engages / releases parking handbrake. |
| **`Q` / `ESC`** | **Safe Exit** | Sends emergency stop command (`brake=1.0`), flushes socket, and restores terminal. |

---

## Log & Report Storage

* **Digital Twin Telemetry Logs:** Saved in `data/logs/`
  * Tabular time-series: `digital_twin_<YYYYMMDD_HHMMSS>.csv`
  * Complete metadata & stats: `digital_twin_<YYYYMMDD_HHMMSS>.json`
* **Verification Reports:** Saved in `reports/`
  * Machine-readable structured results: `verification_report_<YYYYMMDD_HHMMSS>.json`
  * Executive Markdown summary: `verification_report_<YYYYMMDD_HHMMSS>.md`

---

## Troubleshooting & Known Limitations

1. **“CarlaUE4-Linux-Shipping is not responding” (Simulator Freeze):**
   * **Root Cause 1:** CARLA was put into synchronous mode by the bridge, but the bridge was closed or crashed. CARLA will wait indefinitely for ticks.
     * *Fix:* Run `python3 scripts/carla_sim_reset.py` to restore asynchronous mode immediately without restarting CARLA.
   * **Root Cause 2:** Vulkan texture readback crash in UE4.26 (`FPixelReader::WritePixelsToBuffer`).
     * *Fix:* Launch CARLA with `./CarlaUE4.sh -quality-level=Low`.
2. **“Unable to contact service /carla/spawn_object”:**
   * Occurs if `spawn_ego_vehicle.launch` is run without `carla_ros_bridge` active, or if `roscore` retained a dead bridge registration.
   * *Fix:* Run `python3 scripts/carla_sim_reset.py` (which runs `rosnode cleanup`), then launch `roslaunch ros1_carla_demo carla_demo.launch`.
3. **Vehicle not visible in CARLA window:**
   * CARLA's default spectator camera starts at `(0, 0, 0)`.
   * *Fix:* Run `python3 scripts/spectator_follow.py` to attach a third-person chase camera to the Tesla.

---

## Automated Dynamic Maneuver Testing

The [`maneuver_executor.py`](scripts/maneuver_executor.py) executes four sequential vehicle dynamics maneuvers with safety enforcement:

| # | Maneuver | Description | Pass Criteria |
|:-:|:---------|:------------|:--------------|
| 1 | Forward Acceleration | Throttle 0.5 for 3.0s | Speed gain ≥ 4.0 km/h |
| 2 | Service Braking | Full brake to standstill | Stop within 4.0s / 16.0m |
| 3 | Reverse Driving | Reverse gear, throttle 0.5 for 2.5s | Reverse speed ≥ 1.5 km/h |
| 4 | Emergency Stop | Accelerate to ≥ 8.0 km/h then full brake + handbrake | Stop within 3.0s / 12.0m |

**Running maneuvers (requires CARLA + bridge + vehicle active, no competing controllers):**

```bash
source ~/Downloads/IUP26_SV/ros1_carla_demo/set_env.sh

# Start logger in one terminal:
python3 scripts/digital_twin_logger.py --duration 60 --rate 20

# In another terminal, run maneuvers:
python3 scripts/maneuver_executor.py --json-out reports/maneuver_results.json
```

---

## Future Work

1. Record dynamic maneuver telemetry during live execution for full replay verification.
2. Add lateral dynamics tests (lane change, steering response).
3. Add collision detection and obstacle avoidance verification.
4. Test on multiple CARLA maps.
5. Add automated weather/lighting condition variation for robustness testing.
6. Integrate ROS 2 Humble support for forward compatibility.
