#!/usr/bin/env python3
"""
Automated Dynamic Maneuver Executor for CARLA Ego Vehicle.
Part of the IUP26 Digital Twin Assisted Functional Verification Framework.

Sequentially executes four standardized vehicle dynamics maneuvers:
  1. Forward Acceleration : Throttle 0.5 for 3.0 seconds.
  2. Service Braking      : Service brake until vehicle reaches complete standstill.
  3. Reverse Driving      : Confirms standstill, reverse gear with throttle 0.4 for 2.5s, then stop.
  4. Emergency Stop       : Controlled acceleration to safe speed, then immediate full brake (1.0)
                            and parking handbrake lock, measuring dynamic arrest performance.

Requirements & Safety Features:
  - Publishes carla_msgs/CarlaEgoVehicleControl to /carla/ego_vehicle/vehicle_control_cmd.
  - Subscribes to vehicle_status, odometry, and speedometer for real-time state feedback.
  - Enforces strict controller exclusivity: halts if any other node is publishing control commands.
  - Verifies vehicle standstill before engaging reverse transmission.
  - Rejects emergency stop success if the vehicle was stationary when emergency brake was commanded.
  - Records initial speed, final speed, stopping time, and stopping distance for braking tests.
  - Restores a fail-safe halted state (brake=1.0, hand_brake=True) on completion or interrupt.
  - Compatible with Python 3.8, ROS 1 Noetic, and CARLA 0.9.14.

Usage:
  source ~/Downloads/IUP26_SV/ros1_carla_demo/set_env.sh
  python3 scripts/maneuver_executor.py [--role-name ego_vehicle] [--json-out <path>]
"""

import argparse
import json
import math
import os
import sys
import threading
import time

import rospy
from carla_msgs.msg import CarlaEgoVehicleControl, CarlaEgoVehicleStatus
from nav_msgs.msg import Odometry
from rosgraph_msgs.msg import Clock
from std_msgs.msg import Float32


class ManeuverExecutor:
    def __init__(
        self,
        role_name="ego_vehicle",
        publish_rate=20.0,
        settle_time=1.0,
        json_out=None,
    ):
        self.role_name = role_name
        self.publish_rate = publish_rate
        self.settle_time = settle_time
        self.json_out = json_out

        self.cmd_topic = f"/carla/{self.role_name}/vehicle_control_cmd"
        self.status_topic = f"/carla/{self.role_name}/vehicle_status"
        self.odom_topic = f"/carla/{self.role_name}/odometry"
        self.speedo_topic = f"/carla/{self.role_name}/speedometer"

        self.lock = threading.Lock()
        self.sim_time = 0.0

        # Telemetry state
        self.status_speed_kmh = 0.0
        self.speedo_speed_kmh = 0.0
        self.odom_speed_kmh = 0.0
        self.odom_vx = 0.0
        self.odom_x = 0.0
        self.odom_y = 0.0
        self.odom_received = False
        self.status_received = False

        # Results log
        self.maneuver_results = []

        # ROS Publisher
        self.control_pub = rospy.Publisher(
            self.cmd_topic, CarlaEgoVehicleControl, queue_size=1
        )

        # ROS Subscribers
        self.subs = [
            rospy.Subscriber("/clock", Clock, self._clock_cb),
            rospy.Subscriber(self.status_topic, CarlaEgoVehicleStatus, self._status_cb),
            rospy.Subscriber(self.odom_topic, Odometry, self._odom_cb),
            rospy.Subscriber(self.speedo_topic, Float32, self._speedo_cb),
        ]

        # Register shutdown hook for fail-safe stop
        rospy.on_shutdown(self._emergency_halt)

    # -------------------------------------------------------------------------
    # Telemetry Callbacks
    # -------------------------------------------------------------------------
    def _clock_cb(self, msg):
        with self.lock:
            self.sim_time = msg.clock.to_sec()

    def _status_cb(self, msg):
        with self.lock:
            # msg.velocity is in m/s
            self.status_speed_kmh = float(msg.velocity) * 3.6
            self.status_received = True

    def _odom_cb(self, msg):
        with self.lock:
            p = msg.pose.pose.position
            self.odom_x = float(p.x)
            self.odom_y = float(p.y)
            t = msg.twist.twist.linear
            self.odom_vx = float(t.x)
            self.odom_speed_kmh = math.sqrt(t.x * t.x + t.y * t.y + t.z * t.z) * 3.6
            self.odom_received = True

    def _speedo_cb(self, msg):
        with self.lock:
            # msg.data is in m/s
            self.speedo_speed_kmh = float(msg.data) * 3.6

    def get_telemetry_snapshot(self):
        """Thread-safe snapshot of vehicle kinematic state."""
        with self.lock:
            now_sim = self.sim_time if self.sim_time > 0.0 else time.time()
            return {
                "sim_time": now_sim,
                "wall_time": time.time(),
                "status_speed_kmh": self.status_speed_kmh,
                "speedo_speed_kmh": self.speedo_speed_kmh,
                "odom_speed_kmh": self.odom_speed_kmh,
                "odom_vx": self.odom_vx,
                "x": self.odom_x,
                "y": self.odom_y,
            }

    def get_current_speed_kmh(self):
        """Best available vehicle speed in km/h."""
        with self.lock:
            if self.status_received:
                return self.status_speed_kmh
            elif self.odom_received:
                return self.odom_speed_kmh
            return self.speedo_speed_kmh

    # -------------------------------------------------------------------------
    # Controller Exclusivity & Safety Checks
    # -------------------------------------------------------------------------
    def check_competing_controllers(self):
        """
        Verify no other node is publishing to the vehicle control topic.
        Returns:
            (competing_nodes_list, error_str)
        """
        try:
            master = rospy.get_master()
            _, _, state = master.getSystemState()
            pubs = state[0]  # [[topic_name, [node_names]]]
            my_node = rospy.get_name()
            competing = []
            for topic, nodes in pubs:
                if topic == self.cmd_topic:
                    for n in nodes:
                        if n != my_node:
                            competing.append(n)
            return competing, None
        except Exception as e:
            return None, str(e)

    def _emergency_halt(self):
        """Fail-safe command: full service brake, handbrake engaged, zero throttle."""
        try:
            cmd = CarlaEgoVehicleControl()
            cmd.header.stamp = rospy.Time.now()
            cmd.throttle = 0.0
            cmd.brake = 1.0
            cmd.steer = 0.0
            cmd.hand_brake = True
            cmd.reverse = False
            cmd.gear = 1
            cmd.manual_gear_shift = False
            self.control_pub.publish(cmd)
        except Exception:
            pass

    def publish_control(
        self,
        throttle=0.0,
        brake=0.0,
        steer=0.0,
        hand_brake=False,
        reverse=False,
        gear=None,
        manual_gear_shift=False,
    ):
        """Publish a clamped CarlaEgoVehicleControl command with explicit gear & transmission state."""
        cmd = CarlaEgoVehicleControl()
        cmd.header.stamp = rospy.Time.now()
        cmd.throttle = float(max(0.0, min(1.0, throttle)))
        cmd.brake = float(max(0.0, min(1.0, brake)))
        cmd.steer = float(max(-1.0, min(1.0, steer)))
        cmd.hand_brake = bool(hand_brake)
        cmd.reverse = bool(reverse)
        if gear is not None:
            cmd.gear = int(gear)
        else:
            cmd.gear = -1 if reverse else 1
        cmd.manual_gear_shift = bool(manual_gear_shift)
        self.control_pub.publish(cmd)

    def ensure_standstill(self, timeout=4.0, threshold=0.5):
        """Confirm or actively enforce that the vehicle has reached complete standstill."""
        rate = rospy.Rate(self.publish_rate)
        start = time.time()
        while not rospy.is_shutdown() and (time.time() - start) < timeout:
            curr_v = self.get_current_speed_kmh()
            if curr_v <= threshold:
                return True
            # Apply service brake to arrest any residual motion
            self.publish_control(throttle=0.0, brake=1.0, hand_brake=False, reverse=False)
            rate.sleep()
        return self.get_current_speed_kmh() <= threshold

    def stop_and_settle(self, duration=None):
        """Hold vehicle stationary at standstill for settle duration."""
        if duration is None:
            duration = self.settle_time

        rate = rospy.Rate(self.publish_rate)
        start = time.time()
        while not rospy.is_shutdown() and (time.time() - start) < duration:
            self.publish_control(throttle=0.0, brake=1.0, hand_brake=False, reverse=False)
            rate.sleep()

    # -------------------------------------------------------------------------
    # Maneuver 1: Forward Acceleration
    # -------------------------------------------------------------------------
    def execute_forward_acceleration(self, throttle=0.5, duration=3.0):
        print("\n" + "=" * 70)
        print(" [MANEUVER 1/4] Forward Acceleration Test")
        print(f" Target: Throttle {throttle:.2f} for {duration:.1f} s")
        print("=" * 70)

        rate = rospy.Rate(self.publish_rate)
        snap_start = self.get_telemetry_snapshot()
        t_start_sim = snap_start["sim_time"]
        t_start_wall = snap_start["wall_time"]
        v_init = self.get_current_speed_kmh()
        max_speed = v_init

        while not rospy.is_shutdown():
            snap = self.get_telemetry_snapshot()
            elapsed_wall = snap["wall_time"] - t_start_wall
            elapsed_sim = snap["sim_time"] - t_start_sim
            curr_v = self.get_current_speed_kmh()

            if curr_v > max_speed:
                max_speed = curr_v

            # Print live progress
            sys.stdout.write(
                f"\r  [*] Accel Running: elapsed={elapsed_sim:4.2f}s/{duration:.1f}s | "
                f"speed={curr_v:5.1f} km/h (peak: {max_speed:5.1f} km/h)"
            )
            sys.stdout.flush()

            if elapsed_wall >= duration:
                break

            self.publish_control(throttle=throttle, brake=0.0, hand_brake=False, reverse=False)
            rate.sleep()

        snap_end = self.get_telemetry_snapshot()
        t_end_sim = snap_end["sim_time"]
        v_final = self.get_current_speed_kmh()
        speed_gain = max_speed - v_init
        status = "COMPLETED" if speed_gain >= 3.0 else "WARNING_LOW_GAIN"

        print(f"\n  [+] Completed: Initial={v_init:.1f} km/h, Peak={max_speed:.1f} km/h, Final={v_final:.1f} km/h")
        print(f"      Net Speed Gain: {speed_gain:.1f} km/h over {duration:.2f} s")

        result = {
            "maneuver": "1_FORWARD_ACCELERATION",
            "command": {"throttle": throttle, "brake": 0.0, "reverse": False, "hand_brake": False},
            "duration_sec": duration,
            "start_sim_time": round(t_start_sim, 3),
            "end_sim_time": round(t_end_sim, 3),
            "initial_speed_kmh": round(v_init, 2),
            "peak_speed_kmh": round(max_speed, 2),
            "final_speed_kmh": round(v_final, 2),
            "speed_gain_kmh": round(speed_gain, 2),
            "status": status,
        }
        self.maneuver_results.append(result)
        return result

    # -------------------------------------------------------------------------
    # Maneuver 2: Service Braking to Standstill
    # -------------------------------------------------------------------------
    def execute_service_braking(self, brake=1.0, timeout=6.0, standstill_thresh=0.5):
        print("\n" + "=" * 70)
        print(" [MANEUVER 2/4] Service Braking to Standstill Test")
        print(f" Target: Apply brake {brake:.2f} until speed <= {standstill_thresh:.1f} km/h (timeout: {timeout:.1f}s)")
        print("=" * 70)

        rate = rospy.Rate(self.publish_rate)
        snap_start = self.get_telemetry_snapshot()
        t_start_sim = snap_start["sim_time"]
        t_start_wall = snap_start["wall_time"]
        v_init = self.get_current_speed_kmh()
        x_init, y_init = snap_start["x"], snap_start["y"]

        halted = False
        t_halt_sim = None
        dist_traveled = 0.0

        while not rospy.is_shutdown():
            snap = self.get_telemetry_snapshot()
            elapsed_wall = snap["wall_time"] - t_start_wall
            curr_v = self.get_current_speed_kmh()
            dx = snap["x"] - x_init
            dy = snap["y"] - y_init
            dist_traveled = math.sqrt(dx * dx + dy * dy)

            sys.stdout.write(
                f"\r  [*] Braking: elapsed={elapsed_wall:4.2f}s | "
                f"speed={curr_v:5.1f} km/h | dist={dist_traveled:4.1f} m"
            )
            sys.stdout.flush()

            # Check standstill
            if curr_v <= standstill_thresh:
                halted = True
                t_halt_sim = snap["sim_time"]
                break

            if elapsed_wall >= timeout:
                print(f"\n  [!] Safety timeout reached ({timeout:.1f}s) before complete standstill.")
                break

            self.publish_control(throttle=0.0, brake=brake, hand_brake=False, reverse=False)
            rate.sleep()

        # Hold stationary for settle interval
        self.stop_and_settle(self.settle_time)

        snap_end = self.get_telemetry_snapshot()
        t_end_sim = t_halt_sim if t_halt_sim else snap_end["sim_time"]
        v_final = self.get_current_speed_kmh()
        stop_time = (t_end_sim - t_start_sim) if t_end_sim > t_start_sim else (snap_end["wall_time"] - t_start_wall)

        status = "COMPLETED" if halted else "TIMEOUT"
        print(f"\n  [+] Completed: Initial={v_init:.1f} km/h, Final={v_final:.1f} km/h")
        print(f"      Stop Time: {stop_time:.2f} s | Stopping Distance: {dist_traveled:.1f} m | Halted: {halted}")

        result = {
            "maneuver": "2_SERVICE_BRAKING",
            "command": {"throttle": 0.0, "brake": brake, "reverse": False, "hand_brake": False},
            "timeout_sec": timeout,
            "start_sim_time": round(t_start_sim, 3),
            "end_sim_time": round(t_end_sim, 3),
            "initial_speed_kmh": round(v_init, 2),
            "final_speed_kmh": round(v_final, 2),
            "stopping_time_sec": round(stop_time, 2),
            "stopping_distance_m": round(dist_traveled, 2),
            "halted": halted,
            "status": status,
        }
        self.maneuver_results.append(result)
        return result

    # -------------------------------------------------------------------------
    # Maneuver 3: Reverse Driving
    # -------------------------------------------------------------------------
    def execute_reverse_driving(self, throttle=0.5, duration=2.5):
        print("\n" + "=" * 70)
        print(" [MANEUVER 3/4] Reverse Driving Test")
        print(f" Target: Reverse gear (gear=-1), Throttle {throttle:.2f} for {duration:.1f} s")
        print("=" * 70)

        rate = rospy.Rate(self.publish_rate)

        # Step 3a: Release brakes, engage reverse gear via manual_gear_shift=True,
        # and allow CARLA PhysX drivetrain to settle before applying throttle.
        # With use_gear_autobox=True, the autobox may not reliably engage reverse
        # from the 'reverse' flag alone; explicitly selecting gear=-1 with
        # manual_gear_shift=True ensures the transmission locks into reverse.
        # After the maneuver, manual_gear_shift is restored to False.
        print("  [*] Step 3a: Releasing brakes and shifting into reverse (gear=-1, manual_gear_shift=True)...")
        shift_ticks = int(self.publish_rate * 0.5)  # 0.5s settling
        for _ in range(max(1, shift_ticks)):
            if rospy.is_shutdown():
                break
            self.publish_control(
                throttle=0.0,
                brake=0.0,
                hand_brake=False,
                reverse=True,
                gear=-1,
                manual_gear_shift=True,
            )
            rate.sleep()

        snap_start = self.get_telemetry_snapshot()
        t_start_sim = snap_start["sim_time"]
        t_start_wall = snap_start["wall_time"]
        v_init = self.get_current_speed_kmh()
        max_rev_speed = 0.0

        # Step 3b: Reverse driving pulse
        print(f"  [*] Step 3b: Applying reverse throttle {throttle:.2f}...")
        while not rospy.is_shutdown():
            snap = self.get_telemetry_snapshot()
            elapsed_wall = snap["wall_time"] - t_start_wall
            elapsed_sim = snap["sim_time"] - t_start_sim
            curr_v = self.get_current_speed_kmh()
            vx = snap["odom_vx"]

            # In reverse, signed odometry vx is negative
            if vx < 0:
                rev_spd = abs(vx) * 3.6
                if rev_spd > max_rev_speed:
                    max_rev_speed = rev_spd
            else:
                # Fallback: check backward displacement
                dx = snap["x"] - snap_start["x"]
                dy = snap["y"] - snap_start["y"]
                if math.sqrt(dx * dx + dy * dy) > 0.1 and curr_v > max_rev_speed:
                    max_rev_speed = curr_v

            sys.stdout.write(
                f"\r  [*] Reverse Running: elapsed={elapsed_sim:4.2f}s/{duration:.1f}s | "
                f"speed={curr_v:5.1f} km/h (peak rev: {max_rev_speed:5.1f} km/h, vx: {vx:5.2f} m/s)"
            )
            sys.stdout.flush()

            if elapsed_wall >= duration:
                break

            self.publish_control(
                throttle=throttle,
                brake=0.0,
                hand_brake=False,
                reverse=True,
                gear=-1,
                manual_gear_shift=True,
            )
            rate.sleep()

        # Step 3c: Bring vehicle to complete stop after reverse driving
        # Restore manual_gear_shift=False for forward braking
        print("\n  [*] Halting vehicle post-reverse...")
        t_brake_start = time.time()
        while not rospy.is_shutdown() and (time.time() - t_brake_start) < 4.0:
            if self.get_current_speed_kmh() <= 0.3:
                break
            self.publish_control(
                throttle=0.0,
                brake=1.0,
                hand_brake=False,
                reverse=False,
                gear=1,
                manual_gear_shift=False,
            )
            rate.sleep()

        self.stop_and_settle(self.settle_time)

        snap_end = self.get_telemetry_snapshot()
        t_end_sim = snap_end["sim_time"]
        v_final = self.get_current_speed_kmh()
        status = "COMPLETED" if max_rev_speed >= 1.5 else "WARNING_LOW_REVERSE_SPEED"

        print(f"  [+] Completed: Peak Reverse Speed={max_rev_speed:.1f} km/h, Final={v_final:.1f} km/h, Status={status}")

        result = {
            "maneuver": "3_REVERSE_DRIVING",
            "command": {"throttle": throttle, "brake": 0.0, "reverse": True, "gear": -1, "hand_brake": False},
            "duration_sec": duration,
            "start_sim_time": round(t_start_sim, 3),
            "end_sim_time": round(t_end_sim, 3),
            "initial_speed_kmh": round(v_init, 2),
            "peak_reverse_speed_kmh": round(max_rev_speed, 2),
            "final_speed_kmh": round(v_final, 2),
            "status": status,
        }
        self.maneuver_results.append(result)
        return result

    # -------------------------------------------------------------------------
    # Maneuver 4: Dynamic Emergency Stop & Handbrake Lock
    # -------------------------------------------------------------------------
    def execute_emergency_stop(
        self,
        target_speed_kmh=10.0,
        min_approach_speed_kmh=8.0,
        accel_throttle=0.6,
        accel_timeout=4.0,
        standstill_thresh=0.2,
        hold_duration=1.5,
    ):
        """
        Executes dynamic emergency stop test:
          Phase A: Accelerates to safe controlled speed (target: 10.0 km/h, min required: 8.0 km/h).
          Phase B: Immediately commands full brake (1.0) and handbrake (True).
          Phase C: Measures initial speed, stopping time, stopping distance, and standstill lock.
          Rejects test if vehicle was stationary or failed to reach 8.0 km/h approach speed.
        """
        print("\n" + "=" * 70)
        print(" [MANEUVER 4/4] Dynamic Emergency Stop & Handbrake Lock Test")
        print(f" Target: Controlled acceleration to >= {target_speed_kmh:.1f} km/h (min required: {min_approach_speed_kmh:.1f} km/h),")
        print("         then immediate Emergency Stop (brake=1.0, handbrake=True)")
        print("=" * 70)

        rate = rospy.Rate(self.publish_rate)

        # ---------------------------------------------------------------------
        # Phase A: Accelerate to a safe controlled test speed
        # ---------------------------------------------------------------------
        print(f"  [*] Phase A: Accelerating forward to reach safe test speed (target: {target_speed_kmh:.1f} km/h, min: {min_approach_speed_kmh:.1f} km/h)...")
        t_accel_start = time.time()
        while not rospy.is_shutdown() and (time.time() - t_accel_start) < accel_timeout:
            curr_v = self.get_current_speed_kmh()
            sys.stdout.write(f"\r      Current approach speed: {curr_v:5.1f} km/h / {target_speed_kmh:.1f} km/h")
            sys.stdout.flush()
            if curr_v >= target_speed_kmh:
                break
            self.publish_control(throttle=accel_throttle, brake=0.0, hand_brake=False, reverse=False)
            rate.sleep()

        print("")

        # ---------------------------------------------------------------------
        # Phase B: Capture initial conditions and enforce speed prerequisites
        # ---------------------------------------------------------------------
        snap_trigger = self.get_telemetry_snapshot()
        t_trigger_sim = snap_trigger["sim_time"]
        t_trigger_wall = snap_trigger["wall_time"]
        v_initial = self.get_current_speed_kmh()
        x_init, y_init = snap_trigger["x"], snap_trigger["y"]

        # Requirement 1: Stationary rejection guard (speed <= 1.0 km/h)
        if v_initial <= 1.0:
            print(f"  [!] REJECTED: Emergency stop commanded while vehicle was stationary (speed = {v_initial:.1f} km/h).")
            self._emergency_halt()
            self.stop_and_settle(self.settle_time)
            result = {
                "maneuver": "4_EMERGENCY_STOP",
                "command": {"throttle": 0.0, "brake": 1.0, "reverse": False, "hand_brake": True},
                "start_sim_time": round(t_trigger_sim, 3),
                "end_sim_time": round(t_trigger_sim, 3),
                "initial_speed_kmh": round(v_initial, 2),
                "final_speed_kmh": round(v_initial, 2),
                "stopping_time_sec": 0.0,
                "stopping_distance_m": 0.0,
                "handbrake_engaged": True,
                "halted": True,
                "status": "FAIL_ALREADY_STATIONARY",
            }
            self.maneuver_results.append(result)
            return result

        # Requirement 2: Minimum approach speed check (1.0 < speed < 8.0 km/h)
        if v_initial < min_approach_speed_kmh:
            print(f"  [!] FAILED: Vehicle speed is {v_initial:.1f} km/h, which is below the required {min_approach_speed_kmh:.1f} km/h approach threshold.")
            print("      Dynamic emergency stop was NOT triggered. Applying fail-safe brake and aborting maneuver.")
            self._emergency_halt()
            self.stop_and_settle(self.settle_time)
            result = {
                "maneuver": "4_EMERGENCY_STOP",
                "command": {"throttle": 0.0, "brake": 1.0, "reverse": False, "hand_brake": True},
                "start_sim_time": round(t_trigger_sim, 3),
                "end_sim_time": round(t_trigger_sim, 3),
                "initial_speed_kmh": round(v_initial, 2),
                "final_speed_kmh": round(self.get_current_speed_kmh(), 2),
                "stopping_time_sec": 0.0,
                "stopping_distance_m": 0.0,
                "handbrake_engaged": True,
                "halted": True,
                "status": "FAIL_INSUFFICIENT_APPROACH_SPEED",
            }
            self.maneuver_results.append(result)
            return result

        print(f"  [*] Phase B: Triggering EMERGENCY STOP at initial speed: {v_initial:.1f} km/h!")

        # ---------------------------------------------------------------------
        # Phase C: Track stopping arrest until standstill
        # ---------------------------------------------------------------------
        halted = False
        t_halt_sim = None
        stopping_distance = 0.0
        e_timeout = 4.0

        while not rospy.is_shutdown():
            snap = self.get_telemetry_snapshot()
            elapsed_wall = snap["wall_time"] - t_trigger_wall
            curr_v = self.get_current_speed_kmh()
            dx = snap["x"] - x_init
            dy = snap["y"] - y_init
            dist = math.sqrt(dx * dx + dy * dy)

            sys.stdout.write(
                f"\r      Arresting: elapsed={elapsed_wall:4.2f}s | "
                f"speed={curr_v:5.1f} km/h | dist={dist:4.1f} m | Handbrake=LOCKED"
            )
            sys.stdout.flush()

            # Standstill condition
            if curr_v <= standstill_thresh:
                halted = True
                t_halt_sim = snap["sim_time"]
                stopping_distance = dist
                break

            if elapsed_wall >= e_timeout:
                print(f"\n  [!] Safety timeout ({e_timeout:.1f}s) reached during emergency arrest.")
                break

            self.publish_control(throttle=0.0, brake=1.0, hand_brake=True, reverse=False)
            rate.sleep()

        # Hold locked for settle duration
        start_hold = time.time()
        while not rospy.is_shutdown() and (time.time() - start_hold) < hold_duration:
            self.publish_control(throttle=0.0, brake=1.0, hand_brake=True, reverse=False)
            rate.sleep()

        snap_end = self.get_telemetry_snapshot()
        t_end_sim = t_halt_sim if t_halt_sim else snap_end["sim_time"]
        v_final = self.get_current_speed_kmh()
        stop_time = (t_end_sim - t_trigger_sim) if t_end_sim > t_trigger_sim else (snap_end["wall_time"] - t_trigger_wall)

        # Evaluate against verification criteria (time <= 3.0s, dist <= 12.0m, final speed <= 0.2 km/h)
        if not halted:
            status = "TIMEOUT"
        elif stop_time <= 3.0 and stopping_distance <= 12.0 and v_final <= standstill_thresh:
            status = "COMPLETED"
        else:
            status = "FAIL_EXCEEDED_BOUNDS"

        print(f"\n  [+] Emergency Stop Result: Initial Speed = {v_initial:.1f} km/h, Final Speed = {v_final:.1f} km/h")
        print(f"      Stop Time = {stop_time:.2f} s | Stopping Distance = {stopping_distance:.1f} m | Status = {status}")

        result = {
            "maneuver": "4_EMERGENCY_STOP",
            "command": {"throttle": 0.0, "brake": 1.0, "reverse": False, "hand_brake": True},
            "start_sim_time": round(t_trigger_sim, 3),
            "end_sim_time": round(t_end_sim, 3),
            "initial_speed_kmh": round(v_initial, 2),
            "final_speed_kmh": round(v_final, 2),
            "stopping_time_sec": round(stop_time, 2),
            "stopping_distance_m": round(stopping_distance, 2),
            "handbrake_engaged": True,
            "halted": halted,
            "status": status,
        }
        self.maneuver_results.append(result)
        return result

    # -------------------------------------------------------------------------
    # Orchestrator Loop
    # -------------------------------------------------------------------------
    def run_all(self):
        """Execute all four maneuvers sequentially with safety checks."""
        print("=" * 75)
        print("  CARLA Autonomous Vehicle Dynamic Maneuver Test Suite")
        print(f"  Target Role : '{self.role_name}' on topic '{self.cmd_topic}'")
        print("=" * 75)

        # 1. Enforce strict single-controller exclusivity (do not bypass)
        competing, err = self.check_competing_controllers()
        if err is not None:
            print(f"\n[!] ABORT: Failed to query ROS master for controller exclusivity: {err}")
            print("    Cannot safely confirm whether competing control nodes exist. Halting execution.")
            return False

        if competing:
            print(f"\n[!] ERROR: Competing controller node(s) detected publishing to '{self.cmd_topic}':")
            for c in competing:
                print(f"    - {c}")
            print("\n[!] Exiting to prevent conflicting actuator commands.")
            print("    Please stop competing controller nodes (e.g. keyboard_teleop.py) before running maneuvers.")
            return False

        # 2. Wait for feedback topics
        print("\n[*] Waiting for vehicle telemetry feedback...")
        timeout = time.time() + 5.0
        while not rospy.is_shutdown() and time.time() < timeout:
            if self.status_received or self.odom_received:
                break
            time.sleep(0.1)

        if not (self.status_received or self.odom_received):
            print("[-] Error: No vehicle feedback received from bridge. Is ego vehicle spawned?")
            return False

        print(f"[+] Feedback active: current speed = {self.get_current_speed_kmh():.1f} km/h")

        try:
            # Maneuver 1: Forward Acceleration (Throttle 0.5 for 3s)
            self.execute_forward_acceleration(throttle=0.5, duration=3.0)

            # Maneuver 2: Service Braking (Brake until standstill)
            self.execute_service_braking(brake=1.0, timeout=6.0, standstill_thresh=0.5)

            # Check that vehicle has reached standstill before beginning reverse
            print("\n[*] Verifying vehicle standstill before reverse maneuver...")
            if not self.ensure_standstill(timeout=4.0, threshold=0.5):
                print("[-] ABORT: Vehicle failed to reach standstill before reverse maneuver!")
                return False
            print(f"[+] Standstill confirmed (speed: {self.get_current_speed_kmh():.2f} km/h).")

            # Maneuver 3: Reverse Driving (Throttle 0.5 for 2.5s, then stop)
            self.execute_reverse_driving(throttle=0.5, duration=2.5)

            # Check that vehicle has reached standstill before emergency-stop approach
            print("\n[*] Verifying vehicle standstill before emergency stop approach...")
            if not self.ensure_standstill(timeout=4.0, threshold=0.5):
                print("[-] ABORT: Vehicle failed to reach standstill before emergency stop test!")
                return False
            print(f"[+] Standstill confirmed (speed: {self.get_current_speed_kmh():.2f} km/h).")

            # Maneuver 4: Dynamic Emergency Stop (Controlled acceleration to speed, then full brake + handbrake)
            self.execute_emergency_stop(target_speed_kmh=10.0, min_approach_speed_kmh=8.0, accel_throttle=0.6, accel_timeout=4.0)

        finally:
            # Always ensure vehicle is stopped and handbrake locked on exit
            self._emergency_halt()

        # Print Summary Table
        self.print_summary()

        # Export JSON report if requested
        if self.json_out:
            self.export_results(self.json_out)

        return True

    def print_summary(self):
        print("\n" + "=" * 90)
        print("                      MANEUVER EXECUTION SUMMARY TABLE")
        print("=" * 90)
        print(f"{'MANEUVER':<25} {'V_INIT':<12} {'V_FINAL':<12} {'STOP TIME':<12} {'STOP DIST':<12} {'STATUS':<15}")
        print("-" * 90)
        for r in self.maneuver_results:
            name = r["maneuver"]
            vi = f"{r['initial_speed_kmh']:.1f} km/h"
            vf = f"{r['final_speed_kmh']:.1f} km/h"
            t_stop = f"{r.get('stopping_time_sec', '-'):.2f} s" if "stopping_time_sec" in r else "-"
            d_stop = f"{r.get('stopping_distance_m', '-'):.1f} m" if "stopping_distance_m" in r else "-"
            st = r["status"]
            print(f"{name:<25} {vi:<12} {vf:<12} {t_stop:<12} {d_stop:<12} {st:<15}")
        print("=" * 90)
        print("[+] Final vehicle state: HALTED (Throttle: 0.0, Brake: 1.0, Handbrake: TRUE)\n")

    def export_results(self, output_path):
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        payload = {
            "metadata": {
                "role_name": self.role_name,
                "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "total_maneuvers": len(self.maneuver_results),
            },
            "maneuvers": self.maneuver_results,
        }
        with open(output_path, "w") as f:
            json.dump(payload, f, indent=2)
        print(f"[+] Maneuver execution log saved to: {output_path}")


def main():
    parser = argparse.ArgumentParser(
        description="Automated Dynamic Maneuver Executor for CARLA Functional Verification."
    )
    parser.add_argument("--role-name", default="ego_vehicle", help="Vehicle role name")
    parser.add_argument("--rate", type=float, default=20.0, help="Publish rate in Hz")
    parser.add_argument("--settle-time", type=float, default=1.0, help="Pause between maneuvers in seconds")
    parser.add_argument("--json-out", default=None, help="Optional output JSON path for maneuver log")
    args = parser.parse_args(rospy.myargv()[1:])

    rospy.init_node("carla_maneuver_executor", anonymous=False)
    executor = ManeuverExecutor(
        role_name=args.role_name,
        publish_rate=args.rate,
        settle_time=args.settle_time,
        json_out=args.json_out,
    )
    executor.run_all()


if __name__ == "__main__":
    main()
