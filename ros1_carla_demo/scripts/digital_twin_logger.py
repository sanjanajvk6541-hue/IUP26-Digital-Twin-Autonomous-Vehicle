#!/usr/bin/env python3
"""
Digital Twin Telemetry Logger for CARLA Ego Vehicle.

Subscribes to CARLA ROS 1 vehicle topics and records synchronized,
timestamped digital twin telemetry data into structured CSV and JSON formats.

Recorded Topics:
  - /carla/ego_vehicle/vehicle_control_cmd (CarlaEgoVehicleControl)
  - /carla/ego_vehicle/vehicle_status     (CarlaEgoVehicleStatus)
  - /carla/ego_vehicle/odometry           (Odometry)
  - /carla/ego_vehicle/speedometer        (Float32)
  - /carla/ego_vehicle/imu                (Imu)
  - /carla/ego_vehicle/gnss               (NavSatFix)
  - /clock                                (Clock)

Usage:
  source ~/Downloads/IUP26_SV/ros1_carla_demo/set_env.sh
  python3 scripts/digital_twin_logger.py [--duration 10.0] [--rate 20.0] [--out-dir data/logs]
"""

import argparse
import csv
import json
import math
import os
import sys
import threading
import time

import rospy
from carla_msgs.msg import CarlaEgoVehicleControl, CarlaEgoVehicleStatus
from geometry_msgs.msg import Quaternion
from nav_msgs.msg import Odometry
from rosgraph_msgs.msg import Clock
from sensor_msgs.msg import Imu, NavSatFix
from std_msgs.msg import Float32


def quaternion_to_euler(q):
    """Convert a ROS geometry_msgs/Quaternion to Euler angles (roll, pitch, yaw) in degrees."""
    sinr_cosp = 2 * (q.w * q.x + q.y * q.z)
    cosr_cosp = 1 - 2 * (q.x * q.x + q.y * q.y)
    roll = math.atan2(sinr_cosp, cosr_cosp)

    sinp = 2 * (q.w * q.y - q.z * q.x)
    if abs(sinp) >= 1:
        pitch = math.copysign(math.pi / 2, sinp)
    else:
        pitch = math.asin(sinp)

    siny_cosp = 2 * (q.w * q.z + q.x * q.y)
    cosy_cosp = 1 - 2 * (q.y * q.y + q.z * q.z)
    yaw = math.atan2(siny_cosp, cosy_cosp)

    return math.degrees(roll), math.degrees(pitch), math.degrees(yaw)


class DigitalTwinLogger:
    def __init__(self, role_name="ego_vehicle", output_dir="data/logs", sample_rate=20.0):
        self.role_name = role_name
        self.output_dir = output_dir
        self.sample_rate = sample_rate
        self.lock = threading.Lock()
        self.is_recording = False
        self.records = []

        # Message arrival counters and last timestamps for frequency tracking
        self.topic_stats = {
            "control_cmd": {"count": 0, "first_time": None, "last_time": None},
            "vehicle_status": {"count": 0, "first_time": None, "last_time": None},
            "odometry": {"count": 0, "first_time": None, "last_time": None},
            "speedometer": {"count": 0, "first_time": None, "last_time": None},
            "imu": {"count": 0, "first_time": None, "last_time": None},
            "gnss": {"count": 0, "first_time": None, "last_time": None},
        }

        # Current telemetry cache
        self.sim_time = 0.0
        self.odom_received = False
        self.control_data = {"throttle": 0.0, "steer": 0.0, "brake": 0.0, "hand_brake": False, "reverse": False, "gear": 1}
        self.status_data = {"speed_kmh": 0.0, "accel_x": 0.0, "accel_y": 0.0, "accel_z": 0.0}
        self.odom_data = {"x": 0.0, "y": 0.0, "z": 0.0, "roll": 0.0, "pitch": 0.0, "yaw": 0.0, "vx": 0.0, "vy": 0.0, "vz": 0.0, "wz": 0.0}
        self.speedo_data = {"speed_kmh": 0.0}
        self.imu_data = {"ax": 0.0, "ay": 0.0, "az": 0.0, "wx": 0.0, "wy": 0.0, "wz": 0.0}
        self.gnss_data = {"lat": 0.0, "lon": 0.0, "alt": 0.0}

        # Topic paths
        self.topic_cmd = f"/carla/{self.role_name}/vehicle_control_cmd"
        self.topic_status = f"/carla/{self.role_name}/vehicle_status"
        self.topic_odom = f"/carla/{self.role_name}/odometry"
        self.topic_speedo = f"/carla/{self.role_name}/speedometer"
        self.topic_imu = f"/carla/{self.role_name}/imu"
        self.topic_gnss = f"/carla/{self.role_name}/gnss"

        # Subscribers
        self.subs = []

    def _update_stats(self, topic_key):
        # Prefer simulation time from /clock if available; fall back to wall time
        now = self.sim_time if self.sim_time > 0 else time.time()
        s = self.topic_stats[topic_key]
        s["count"] += 1
        if s["first_time"] is None:
            s["first_time"] = now
        s["last_time"] = now

    def _clock_cb(self, msg):
        with self.lock:
            self.sim_time = msg.clock.to_sec()

    def _control_cb(self, msg):
        with self.lock:
            self._update_stats("control_cmd")
            self.control_data["throttle"] = float(msg.throttle)
            self.control_data["steer"] = float(msg.steer)
            self.control_data["brake"] = float(msg.brake)
            self.control_data["hand_brake"] = bool(msg.hand_brake)
            self.control_data["reverse"] = bool(msg.reverse)
            self.control_data["gear"] = int(msg.gear)

    def _status_cb(self, msg):
        with self.lock:
            self._update_stats("vehicle_status")
            self.status_data["speed_kmh"] = float(msg.velocity) * 3.6
            self.status_data["accel_x"] = float(msg.acceleration.linear.x)
            self.status_data["accel_y"] = float(msg.acceleration.linear.y)
            self.status_data["accel_z"] = float(msg.acceleration.linear.z)

    def _odom_cb(self, msg):
        with self.lock:
            self._update_stats("odometry")
            p = msg.pose.pose.position
            self.odom_data["x"] = float(p.x)
            self.odom_data["y"] = float(p.y)
            self.odom_data["z"] = float(p.z)
            self.odom_received = True

            r, pt, y = quaternion_to_euler(msg.pose.pose.orientation)
            self.odom_data["roll"] = r
            self.odom_data["pitch"] = pt
            self.odom_data["yaw"] = y

            t = msg.twist.twist
            self.odom_data["vx"] = float(t.linear.x)
            self.odom_data["vy"] = float(t.linear.y)
            self.odom_data["vz"] = float(t.linear.z)
            self.odom_data["wz"] = float(t.angular.z)

    def _speedo_cb(self, msg):
        with self.lock:
            self._update_stats("speedometer")
            self.speedo_data["speed_kmh"] = float(msg.data) * 3.6

    def _imu_cb(self, msg):
        with self.lock:
            self._update_stats("imu")
            self.imu_data["ax"] = float(msg.linear_acceleration.x)
            self.imu_data["ay"] = float(msg.linear_acceleration.y)
            self.imu_data["az"] = float(msg.linear_acceleration.z)
            self.imu_data["wx"] = float(msg.angular_velocity.x)
            self.imu_data["wy"] = float(msg.angular_velocity.y)
            self.imu_data["wz"] = float(msg.angular_velocity.z)

    def _gnss_cb(self, msg):
        with self.lock:
            self._update_stats("gnss")
            self.gnss_data["lat"] = float(msg.latitude)
            self.gnss_data["lon"] = float(msg.longitude)
            self.gnss_data["alt"] = float(msg.altitude)

    def start_recording(self):
        """Register subscribers and start background sampling loop."""
        self.subs = [
            rospy.Subscriber("/clock", Clock, self._clock_cb),
            rospy.Subscriber(self.topic_cmd, CarlaEgoVehicleControl, self._control_cb),
            rospy.Subscriber(self.topic_status, CarlaEgoVehicleStatus, self._status_cb),
            rospy.Subscriber(self.topic_odom, Odometry, self._odom_cb),
            rospy.Subscriber(self.topic_speedo, Float32, self._speedo_cb),
            rospy.Subscriber(self.topic_imu, Imu, self._imu_cb),
            rospy.Subscriber(self.topic_gnss, NavSatFix, self._gnss_cb),
        ]
        self.records = []
        self.is_recording = True

    def sample_snapshot(self):
        """Take a thread-safe snapshot of the current state and append to records."""
        with self.lock:
            if not self.odom_received or self.sim_time <= 0:
                return None

            now_wall = time.time()
            now_sim = self.sim_time

            record = {
                "wall_time": round(now_wall, 4),
                "sim_time": round(now_sim, 4),
                "speed_status_kmh": round(self.status_data["speed_kmh"], 2),
                "speed_speedo_kmh": round(self.speedo_data["speed_kmh"], 2),
                "throttle": round(self.control_data["throttle"], 3),
                "steer": round(self.control_data["steer"], 3),
                "brake": round(self.control_data["brake"], 3),
                "hand_brake": self.control_data["hand_brake"],
                "reverse": self.control_data["reverse"],
                "gear": self.control_data["gear"],
                "pos_x": round(self.odom_data["x"], 3),
                "pos_y": round(self.odom_data["y"], 3),
                "pos_z": round(self.odom_data["z"], 3),
                "roll_deg": round(self.odom_data["roll"], 2),
                "pitch_deg": round(self.odom_data["pitch"], 2),
                "yaw_deg": round(self.odom_data["yaw"], 2),
                "vel_x": round(self.odom_data["vx"], 3),
                "vel_y": round(self.odom_data["vy"], 3),
                "vel_z": round(self.odom_data["vz"], 3),
                "ang_vel_z": round(self.odom_data["wz"], 3),
                "imu_ax": round(self.imu_data["ax"], 3),
                "imu_ay": round(self.imu_data["ay"], 3),
                "imu_az": round(self.imu_data["az"], 3),
                "gnss_lat": round(self.gnss_data["lat"], 6),
                "gnss_lon": round(self.gnss_data["lon"], 6),
                "gnss_alt": round(self.gnss_data["alt"], 2),
            }
            self.records.append(record)
            return record

    def stop_recording(self):
        """Unsubscribe from topics and finalize logging."""
        self.is_recording = False
        for s in self.subs:
            try:
                s.unregister()
            except Exception:
                pass
        self.subs = []

    def export_data(self, base_name=None):
        """Export recorded data to CSV and JSON formats."""
        if not os.path.exists(self.output_dir):
            os.makedirs(self.output_dir, exist_ok=True)

        if base_name is None:
            base_name = f"digital_twin_{time.strftime('%Y%m%d_%H%M%S')}"

        csv_path = os.path.join(self.output_dir, f"{base_name}.csv")
        json_path = os.path.join(self.output_dir, f"{base_name}.json")

        if not self.records:
            print("  [!] Warning: No telemetry records captured to export.")
            return None, None

        # 1. Write CSV
        fieldnames = list(self.records[0].keys())
        with open(csv_path, mode="w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(self.records)

        # 2. Compute summary metadata & write JSON
        frequencies = {}
        for key, stats in self.topic_stats.items():
            cnt = stats["count"]
            if stats["first_time"] and stats["last_time"] and stats["last_time"] > stats["first_time"]:
                duration = stats["last_time"] - stats["first_time"]
                freq = round(cnt / duration, 2)
            else:
                freq = 0.0
            frequencies[key] = {"message_count": cnt, "effective_frequency_hz": freq}

        json_payload = {
            "metadata": {
                "session_name": base_name,
                "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "total_records": len(self.records),
                "configured_sample_rate_hz": self.sample_rate,
                "topic_statistics": frequencies,
                "role_name": self.role_name,
            },
            "records": self.records,
        }

        with open(json_path, mode="w") as f:
            json.dump(json_payload, f, indent=2)

        print(f"  [+] Digital Twin log saved:")
        print(f"      CSV : {csv_path} ({len(self.records)} rows)")
        print(f"      JSON: {json_path}")
        return csv_path, json_path


def run_standalone():
    parser = argparse.ArgumentParser(description="Digital Twin Telemetry Logger for CARLA Ego Vehicle")
    parser.add_argument("--role-name", default="ego_vehicle", help="Target vehicle role name")
    parser.add_argument("--duration", type=float, default=10.0, help="Logging duration in seconds (0 = run until Ctrl+C)")
    parser.add_argument("--rate", type=float, default=20.0, help="Sampling rate in Hz")
    default_logs = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "logs")
    parser.add_argument("--out-dir", default=default_logs, help="Output directory")
    args = parser.parse_args()

    rospy.init_node("digital_twin_logger", anonymous=True)
    logger = DigitalTwinLogger(role_name=args.role_name, output_dir=args.out_dir, sample_rate=args.rate)
    logger.start_recording()

    print(f"Starting Digital Twin Logger on role '{args.role_name}' at {args.rate} Hz...")
    if args.duration > 0:
        print(f"Recording for {args.duration} seconds (or press Ctrl+C)...")
    else:
        print("Recording indefinitely. Press Ctrl+C to stop.")

    rate = rospy.Rate(args.rate)
    start_time = time.time()

    try:
        while not rospy.is_shutdown():
            logger.sample_snapshot()
            if args.duration > 0 and (time.time() - start_time) >= args.duration:
                break
            rate.sleep()
    except KeyboardInterrupt:
        print("\nRecording stopped by user.")
    finally:
        logger.stop_recording()
        logger.export_data()


if __name__ == "__main__":
    run_standalone()
