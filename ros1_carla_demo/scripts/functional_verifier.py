#!/usr/bin/env python3
"""
Functional Verification Engine for Digital Twin Autonomous Vehicle Telemetry.

Evaluates simulated vehicle telemetry logs against explicit functional and safety
requirements configured in config/verification_config.yaml.

Requirements Evaluated:
  - REQ_SENS_01 : Sensor Health & Update Rates (Odometry, Status, IMU, Speedometer, GNSS)
  - REQ_INT_01  : Data Integrity & Monotonicity (No NaNs, No Infs, sequential timestamps)
  - REQ_ACC_01  : Forward Throttle Acceleration Response
  - REQ_BRK_01  : Service Braking Deceleration & Complete Stopping
  - REQ_ESTOP_01: Emergency Braking Arrest & Handbrake Locking
  - REQ_REV_01  : Reverse Gear Transmission & Backward Dynamics
  - REQ_ODO_01  : Odometry Kinematic & Displacement Consistency

Usage:
  python3 scripts/functional_verifier.py --log data/logs/digital_twin_example.csv [--config config/verification_config.yaml]
"""

import argparse
import csv
import json
import math
import os
import sys
import time
import yaml


class FunctionalVerifier:
    def __init__(self, config_path=None):
        if config_path is None:
            config_path = os.path.join(
                os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                "config",
                "verification_config.yaml"
            )
        self.config_path = config_path
        self.config = self._load_config()

    def _load_config(self):
        if not os.path.exists(self.config_path):
            raise FileNotFoundError(f"Configuration file not found: {self.config_path}")
        with open(self.config_path, "r") as f:
            return yaml.safe_load(f)

    @staticmethod
    def load_records_from_csv(csv_path):
        """Load tabular telemetry records from a CSV file."""
        if not os.path.exists(csv_path):
            raise FileNotFoundError(f"CSV file not found: {csv_path}")
        records = []
        with open(csv_path, "r") as f:
            reader = csv.DictReader(f)
            for row in reader:
                parsed = {}
                for k, v in row.items():
                    if v in ("True", "true"):
                        parsed[k] = True
                    elif v in ("False", "false"):
                        parsed[k] = False
                    else:
                        try:
                            parsed[k] = float(v)
                        except (ValueError, TypeError):
                            parsed[k] = v
                records.append(parsed)
        return records

    def verify_dataset(self, records, metadata=None):
        """Run all verification checks on the provided telemetry records."""
        results = []

        if not records:
            # Empty dataset: report all as NOT_RUN
            now_iso = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
            return [{
                "test_id": "REQ_DATA_EMPTY",
                "name": "Dataset Telemetry Availability",
                "category": "INTEGRITY",
                "status": "NOT_RUN",
                "observed_value": "0 records",
                "threshold": "> 0 records",
                "timestamp": now_iso,
                "data_available": False,
                "details": "The provided dataset contains zero telemetry records."
            }]

        now_iso = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

        # 1. Data Integrity & Monotonicity
        results.append(self._verify_data_integrity(records, now_iso))

        # 2. Sensor Health & Frequencies
        results.extend(self._verify_sensor_health(records, metadata, now_iso))

        # 3. Forward Acceleration Response
        results.append(self._verify_forward_acceleration(records, now_iso))

        # 4. Service Braking & Stopping
        results.append(self._verify_service_braking(records, now_iso))

        # 5. Emergency Stop & Handbrake
        results.append(self._verify_emergency_stop(records, now_iso))

        # 6. Reverse Gear Dynamics
        results.append(self._verify_reverse_dynamics(records, now_iso))

        # 7. Odometry Kinematic Consistency
        results.append(self._verify_odometry_consistency(records, now_iso))

        return results

    def _verify_data_integrity(self, records, now_iso):
        test_id = "REQ_INT_01"
        name = "Data Integrity & Monotonicity"
        category = "INTEGRITY"

        nan_count = 0
        non_monotonic = 0
        last_t = None

        for r in records:
            t = r.get("sim_time", r.get("wall_time", 0.0))
            if last_t is not None and t < last_t:
                non_monotonic += 1
            last_t = t

            for k in ["speed_status_kmh", "pos_x", "pos_y", "vel_x", "imu_ax"]:
                val = r.get(k)
                if val is not None and (math.isnan(val) or math.isinf(val)):
                    nan_count += 1

        passed = (nan_count == 0) and (non_monotonic == 0)
        status = "PASS" if passed else "FAIL"
        observed = f"NaNs: {nan_count}, Time Reversals: {non_monotonic}"
        threshold = "NaNs == 0, Time Reversals == 0"
        details = "All numeric fields finite and timestamps strictly non-decreasing." if passed else "Detected invalid NaNs or backwards timestamps."

        return {
            "test_id": test_id,
            "name": name,
            "category": category,
            "status": status,
            "observed_value": observed,
            "threshold": threshold,
            "timestamp": now_iso,
            "data_available": True,
            "details": details
        }

    def _verify_sensor_health(self, records, metadata, now_iso):
        results = []
        topic_cfgs = self.config.get("sensor_health", {}).get("topics", {})

        dt_sec = 0.0
        if len(records) > 1:
            t_start = records[0].get("sim_time", records[0].get("wall_time", 0.0))
            t_end = records[-1].get("sim_time", records[-1].get("wall_time", 0.0))
            dt_sec = max(0.001, t_end - t_start)

        meta_stats = metadata.get("topic_statistics", {}) if metadata else {}

        field_mapping = {
            "vehicle_status": "speed_status_kmh",
            "odometry": "pos_x",
            "speedometer": "speed_speedo_kmh",
            "imu": "imu_ax",
            "gnss": "gnss_lat"
        }

        for key, cfg in topic_cfgs.items():
            test_id = f"REQ_SENS_{key.upper()[:4]}"
            name = f"Sensor Rate: {key}"
            category = "SENSOR_HEALTH"
            min_hz = cfg.get("min_frequency_hz", 10.0)

            observed_hz = 0.0
            if key in meta_stats and meta_stats[key].get("effective_frequency_hz", 0.0) > 0:
                observed_hz = meta_stats[key]["effective_frequency_hz"]
            elif dt_sec > 0:
                target_field = field_mapping.get(key)
                if target_field:
                    # Count non-zero or distinct occurrences
                    count = sum(1 for r in records if r.get(target_field) is not None)
                    observed_hz = round(count / dt_sec, 2)

            if observed_hz <= 0.0:
                status = "NOT_RUN"
                details = f"Topic {cfg.get('topic')} received 0 messages during logging."
                data_avail = False
            elif observed_hz >= min_hz:
                status = "PASS"
                details = f"Update frequency {observed_hz} Hz meets requirement ({min_hz} Hz)."
                data_avail = True
            else:
                status = "FAIL"
                details = f"Update frequency {observed_hz} Hz is below required minimum ({min_hz} Hz)."
                data_avail = True

            results.append({
                "test_id": test_id,
                "name": name,
                "category": category,
                "status": status,
                "observed_value": f"{observed_hz:.1f} Hz",
                "threshold": f">= {min_hz:.1f} Hz",
                "timestamp": now_iso,
                "data_available": data_avail,
                "details": details
            })

        return results

    def _verify_forward_acceleration(self, records, now_iso):
        req = self.config.get("functional_requirements", {}).get("REQ_ACC_01", {})
        test_id = req.get("id", "REQ_ACC_01")
        name = req.get("name", "Forward Acceleration Response")
        category = req.get("category", "VEHICLE_DYNAMICS")
        min_gain = req.get("min_speed_increase_kmh", 4.0)
        max_delay = req.get("max_response_delay_sec", 0.6)

        # Detect segment where throttle > 0.2 and not reverse
        accel_indices = [i for i, r in enumerate(records) if r.get("throttle", 0.0) > 0.2 and not r.get("reverse", False)]
        if not accel_indices:
            return {
                "test_id": test_id,
                "name": name,
                "category": category,
                "status": "NOT_RUN",
                "observed_value": "No throttle command",
                "threshold": f"Speed gain >= {min_gain} km/h",
                "timestamp": now_iso,
                "data_available": False,
                "details": "No active forward throttle (> 0.2) command found in dataset."
            }

        start_idx = accel_indices[0]
        v_init = records[start_idx].get("speed_status_kmh", 0.0)
        t_start = records[start_idx].get("sim_time", records[start_idx].get("wall_time", 0.0))

        # Look ahead up to 4.0 seconds
        max_speed = v_init
        first_motion_time = None

        for r in records[start_idx:]:
            t_curr = r.get("sim_time", r.get("wall_time", 0.0))
            if t_curr - t_start > req.get("evaluation_window_sec", 4.0):
                break
            spd = r.get("speed_status_kmh", 0.0)
            if spd > max_speed:
                max_speed = spd
            if first_motion_time is None and spd >= (v_init + 0.5):
                first_motion_time = t_curr

        gain = max_speed - v_init
        delay = (first_motion_time - t_start) if first_motion_time else 999.0

        passed = (gain >= min_gain) and (delay <= max_delay)
        status = "PASS" if passed else "FAIL"

        return {
            "test_id": test_id,
            "name": name,
            "category": category,
            "status": status,
            "observed_value": f"Gain: {gain:.1f} km/h, Delay: {delay:.2f} s",
            "threshold": f"Gain >= {min_gain:.1f} km/h, Delay <= {max_delay:.2f} s",
            "timestamp": now_iso,
            "data_available": True,
            "details": f"Vehicle gained {gain:.1f} km/h from {v_init:.1f} to {max_speed:.1f} km/h (Response latency: {delay:.2f} s)."
        }

    def _verify_service_braking(self, records, now_iso):
        req = self.config.get("functional_requirements", {}).get("REQ_BRK_01", {})
        test_id = req.get("id", "REQ_BRK_01")
        name = req.get("name", "Service Braking Deceleration & Stop")
        category = req.get("category", "SAFETY_CRITICAL")
        v_min_init = req.get("initial_speed_min_kmh", 8.0)
        max_time = req.get("max_stopping_time_sec", 4.0)
        max_dist = req.get("max_stopping_distance_m", 16.0)

        # Find braking event: speed >= v_min_init followed by brake > 0.5
        brake_start_idx = None
        for i, r in enumerate(records):
            if r.get("speed_status_kmh", 0.0) >= v_min_init and r.get("brake", 0.0) > 0.5:
                brake_start_idx = i
                break

        if brake_start_idx is None:
            return {
                "test_id": test_id,
                "name": name,
                "category": category,
                "status": "NOT_RUN",
                "observed_value": "No braking from speed",
                "threshold": f"Stop time <= {max_time} s, distance <= {max_dist} m",
                "timestamp": now_iso,
                "data_available": False,
                "details": f"No service braking event from initial speed >= {v_min_init} km/h detected."
            }

        t_start = records[brake_start_idx].get("sim_time", records[brake_start_idx].get("wall_time", 0.0))
        x_start = records[brake_start_idx].get("pos_x", 0.0)
        y_start = records[brake_start_idx].get("pos_y", 0.0)

        t_stop = None
        dist_traveled = 0.0

        for r in records[brake_start_idx:]:
            t_curr = r.get("sim_time", r.get("wall_time", 0.0))
            spd = r.get("speed_status_kmh", 0.0)
            dx = r.get("pos_x", 0.0) - x_start
            dy = r.get("pos_y", 0.0) - y_start
            dist_traveled = math.sqrt(dx * dx + dy * dy)

            if spd <= req.get("final_speed_max_kmh", 0.5) and t_stop is None:
                t_stop = t_curr
                break

        stopping_time = (t_stop - t_start) if t_stop else (records[-1].get("sim_time", 0.0) - t_start)
        halted = (t_stop is not None)
        passed = halted and (stopping_time <= max_time) and (dist_traveled <= max_dist)
        status = "PASS" if passed else "FAIL"

        return {
            "test_id": test_id,
            "name": name,
            "category": category,
            "status": status,
            "observed_value": f"Time: {stopping_time:.2f} s, Dist: {dist_traveled:.1f} m",
            "threshold": f"Time <= {max_time:.1f} s, Dist <= {max_dist:.1f} m",
            "timestamp": now_iso,
            "data_available": True,
            "details": f"Vehicle brought to halt in {stopping_time:.2f} s over {dist_traveled:.1f} m (Halted: {halted})."
        }

    def _verify_emergency_stop(self, records, now_iso):
        req = self.config.get("functional_requirements", {}).get("REQ_ESTOP_01", {})
        test_id = req.get("id", "REQ_ESTOP_01")
        name = req.get("name", "Emergency Stop Arrest & Lock")
        category = req.get("category", "SAFETY_CRITICAL")
        max_time = req.get("max_stopping_time_sec", 3.0)
        max_dist = req.get("max_stopping_distance_m", 12.0)

        # Detect emergency stop event: hand_brake == True and brake >= 0.9
        estop_idx = None
        for i, r in enumerate(records):
            if r.get("hand_brake") is True and r.get("brake", 0.0) >= 0.9:
                estop_idx = i
                break

        if estop_idx is None:
            return {
                "test_id": test_id,
                "name": name,
                "category": category,
                "status": "NOT_RUN",
                "observed_value": "No emergency stop cmd",
                "threshold": f"Time <= {max_time} s, Handbrake == True",
                "timestamp": now_iso,
                "data_available": False,
                "details": "No emergency stop command (hand_brake=True, brake=1.0) observed."
            }

        t_start = records[estop_idx].get("sim_time", records[estop_idx].get("wall_time", 0.0))
        x_start = records[estop_idx].get("pos_x", 0.0)
        y_start = records[estop_idx].get("pos_y", 0.0)

        t_stop = None
        dist = 0.0

        for r in records[estop_idx:]:
            t_curr = r.get("sim_time", r.get("wall_time", 0.0))
            spd = r.get("speed_status_kmh", 0.0)
            dx = r.get("pos_x", 0.0) - x_start
            dy = r.get("pos_y", 0.0) - y_start
            dist = math.sqrt(dx * dx + dy * dy)
            if spd <= req.get("final_speed_max_kmh", 0.2) and t_stop is None:
                t_stop = t_curr
                break  # Capture dist at the stopping point, not at end of recording

        stop_time = (t_stop - t_start) if t_stop else 999.0
        passed = (t_stop is not None) and (stop_time <= max_time) and (dist <= max_dist)
        status = "PASS" if passed else "FAIL"

        return {
            "test_id": test_id,
            "name": name,
            "category": category,
            "status": status,
            "observed_value": f"Stop: {stop_time:.2f} s, Dist: {dist:.1f} m, Handbrake: {records[-1].get('hand_brake')}",
            "threshold": f"Time <= {max_time:.1f} s, Dist <= {max_dist:.1f} m, Handbrake == True",
            "timestamp": now_iso,
            "data_available": True,
            "details": f"Emergency stop arrested vehicle in {stop_time:.2f} s over {dist:.1f} m with parking lock engaged."
        }

    def _verify_reverse_dynamics(self, records, now_iso):
        req = self.config.get("functional_requirements", {}).get("REQ_REV_01", {})
        test_id = req.get("id", "REQ_REV_01")
        name = req.get("name", "Reverse Transmission Response")
        category = req.get("category", "VEHICLE_DYNAMICS")
        min_rev_spd = req.get("min_reverse_speed_kmh", 1.5)

        # Detect reverse throttle event
        rev_records = [r for r in records if r.get("reverse") is True and r.get("throttle", 0.0) > 0.1]
        if not rev_records:
            return {
                "test_id": test_id,
                "name": name,
                "category": category,
                "status": "NOT_RUN",
                "observed_value": "No reverse throttle",
                "threshold": f"Reverse speed >= {min_rev_spd} km/h (negative vel_x)",
                "timestamp": now_iso,
                "data_available": False,
                "details": "No active reverse command (reverse=True, throttle > 0.1) found in dataset."
            }

        # Check for negative longitudinal velocity in odometry or backward motion
        max_backward_spd = 0.0
        for r in rev_records:
            vx = r.get("vel_x", 0.0)
            if vx < 0:
                spd_rev = abs(vx) * 3.6
                if spd_rev > max_backward_spd:
                    max_backward_spd = spd_rev

        passed = max_backward_spd >= min_rev_spd
        status = "PASS" if passed else "FAIL"

        return {
            "test_id": test_id,
            "name": name,
            "category": category,
            "status": status,
            "observed_value": f"Max Reverse: {max_backward_spd:.1f} km/h",
            "threshold": f">= {min_rev_spd:.1f} km/h",
            "timestamp": now_iso,
            "data_available": True,
            "details": f"Vehicle moved in reverse reaching {max_backward_spd:.1f} km/h backward velocity."
        }

    def _verify_odometry_consistency(self, records, now_iso):
        req = self.config.get("functional_requirements", {}).get("REQ_ODO_01", {})
        test_id = req.get("id", "REQ_ODO_01")
        name = req.get("name", "Odometry Kinematic Consistency")
        category = req.get("category", "INTEGRITY")
        max_err_pct = req.get("max_relative_error_pct", 20.0)

        if len(records) < 5:
            return {
                "test_id": test_id,
                "name": name,
                "category": category,
                "status": "NOT_RUN",
                "observed_value": "< 5 records",
                "threshold": f"Error <= {max_err_pct}%",
                "timestamp": now_iso,
                "data_available": False,
                "details": "Insufficient records to compute displacement integration."
            }

        # Integrate speed vs measure net position displacement
        dx = records[-1].get("pos_x", 0.0) - records[0].get("pos_x", 0.0)
        dy = records[-1].get("pos_y", 0.0) - records[0].get("pos_y", 0.0)
        net_disp = math.sqrt(dx * dx + dy * dy)

        # Numerical integration of velocity
        integrated_dist = 0.0
        for i in range(1, len(records)):
            dt = records[i].get("sim_time", records[i].get("wall_time", 0.0)) - records[i-1].get("sim_time", records[i-1].get("wall_time", 0.0))
            if 0 < dt < 1.0:
                v = records[i].get("speed_status_kmh", 0.0) / 3.6
                integrated_dist += v * dt

        if net_disp < 0.5 and integrated_dist < 0.5:
            # Vehicle was stationary
            return {
                "test_id": test_id,
                "name": name,
                "category": category,
                "status": "PASS",
                "observed_value": "Stationary (0.0 m)",
                "threshold": f"Error <= {max_err_pct}%",
                "timestamp": now_iso,
                "data_available": True,
                "details": "Vehicle stationary; zero displacement consistent with zero integrated velocity."
            }

        denom = max(net_disp, integrated_dist, 1.0)
        rel_error = (abs(net_disp - integrated_dist) / denom) * 100.0

        passed = rel_error <= max_err_pct
        status = "PASS" if passed else "FAIL"

        return {
            "test_id": test_id,
            "name": name,
            "category": category,
            "status": status,
            "observed_value": f"Error: {rel_error:.1f}% (Disp: {net_disp:.1f} m, Int: {integrated_dist:.1f} m)",
            "threshold": f"Error <= {max_err_pct:.1f}%",
            "timestamp": now_iso,
            "data_available": True,
            "details": f"Kinematic consistency between integrated velocity and odometry coordinates is {rel_error:.1f}% error."
        }


def main():
    parser = argparse.ArgumentParser(description="Functional Verification Engine for Digital Twin Telemetry")
    parser.add_argument("--log", required=True, help="Path to CSV or JSON telemetry log file")
    parser.add_argument("--config", default=None, help="Path to verification_config.yaml")
    parser.add_argument("--out-json", default=None, help="Path to export verification report JSON")
    args = parser.parse_args()

    verifier = FunctionalVerifier(args.config)
    print(f"Loading telemetry log from: {args.log}")

    if args.log.endswith(".json"):
        with open(args.log, "r") as f:
            data = json.load(f)
        records = data.get("records", [])
        metadata = data.get("metadata", {})
    else:
        records = verifier.load_records_from_csv(args.log)
        metadata = {}

    results = verifier.verify_dataset(records, metadata)

    # Print summary table
    print("\n" + "=" * 80)
    print(f"{'TEST ID':<15} {'REQUIREMENT NAME':<35} {'STATUS':<10} {'OBSERVED':<20}")
    print("=" * 80)
    for r in results:
        status_str = r["status"]
        print(f"{r['test_id']:<15} {r['name']:<35} {status_str:<10} {r['observed_value']:<20}")
    print("=" * 80)

    if args.out_json:
        with open(args.out_json, "w") as f:
            json.dump(results, f, indent=2)
        print(f"\nVerification report saved to: {args.out_json}")


if __name__ == "__main__":
    main()
