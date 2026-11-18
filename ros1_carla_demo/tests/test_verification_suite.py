#!/usr/bin/env python3
"""
Unit Test Suite for Digital Twin Verification Engine and Logger.

Tests offline functionality, evaluation algorithms, boundary thresholds,
data integrity checks, and report serialization without requiring CARLA or ROS master.
"""

import math
import os
import sys
import unittest

# Add scripts directory to path
sys.path.append(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))

from functional_verifier import FunctionalVerifier
from digital_twin_logger import quaternion_to_euler


class TestDigitalTwinVerification(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.verifier = FunctionalVerifier()

    def test_quaternion_to_euler_conversion(self):
        """Verify quaternion to Euler conversion angles."""
        class MockQ:
            def __init__(self, x, y, z, w):
                self.x, self.y, self.z, self.w = x, y, z, w

        # Identity quaternion -> 0, 0, 0
        r, p, y = quaternion_to_euler(MockQ(0, 0, 0, 1))
        self.assertAlmostEqual(r, 0.0, places=2)
        self.assertAlmostEqual(p, 0.0, places=2)
        self.assertAlmostEqual(y, 0.0, places=2)

        # 90 deg Yaw about Z
        r, p, y = quaternion_to_euler(MockQ(0, 0, math.sin(math.radians(45)), math.cos(math.radians(45))))
        self.assertAlmostEqual(y, 90.0, places=2)

    def test_data_integrity_valid_records(self):
        """Verify that finite numeric records pass data integrity check."""
        records = [
            {"sim_time": 0.0, "speed_status_kmh": 0.0, "pos_x": 0.0, "pos_y": 0.0, "vel_x": 0.0, "imu_ax": 0.0},
            {"sim_time": 0.1, "speed_status_kmh": 1.0, "pos_x": 0.1, "pos_y": 0.0, "vel_x": 0.2, "imu_ax": 0.1},
            {"sim_time": 0.2, "speed_status_kmh": 2.0, "pos_x": 0.3, "pos_y": 0.0, "vel_x": 0.5, "imu_ax": 0.2},
        ]
        res = self.verifier._verify_data_integrity(records, "2026-10-29T00:00:00Z")
        self.assertEqual(res["status"], "PASS")

    def test_data_integrity_detects_nan(self):
        """Verify that NaN or backwards timestamps fail data integrity."""
        records = [
            {"sim_time": 0.0, "speed_status_kmh": float("nan"), "pos_x": 0.0, "pos_y": 0.0, "vel_x": 0.0, "imu_ax": 0.0},
        ]
        res = self.verifier._verify_data_integrity(records, "2026-10-29T00:00:00Z")
        self.assertEqual(res["status"], "FAIL")

    def test_forward_acceleration_pass(self):
        """Synthetic acceleration from 0 to 15 km/h within 2s should PASS REQ_ACC_01."""
        records = []
        for i in range(30):
            t = round(i * 0.1, 2)
            spd = 0.0 if t < 0.2 else min(15.0, (t - 0.2) * 8.0)
            records.append({
                "sim_time": t,
                "throttle": 0.6 if t >= 0.2 else 0.0,
                "reverse": False,
                "speed_status_kmh": spd
            })
        res = self.verifier._verify_forward_acceleration(records, "2026-10-29T00:00:00Z")
        self.assertEqual(res["status"], "PASS")
        self.assertTrue("Gain: 15.0 km/h" in res["observed_value"])

    def test_forward_acceleration_fail(self):
        """Synthetic acceleration with negligible speed increase should FAIL REQ_ACC_01."""
        records = []
        for i in range(20):
            t = i * 0.1
            records.append({
                "sim_time": t,
                "throttle": 0.5,
                "reverse": False,
                "speed_status_kmh": 0.5  # Gain is only 0.5 km/h, well below threshold 4.0
            })
        res = self.verifier._verify_forward_acceleration(records, "2026-10-29T00:00:00Z")
        self.assertEqual(res["status"], "FAIL")

    def test_service_braking_pass(self):
        """Vehicle traveling at 15 km/h stopping in 1.5s over 5m should PASS REQ_BRK_01."""
        records = []
        for i in range(25):
            t = i * 0.1
            if t < 0.5:
                spd = 15.0
                brk = 0.0
                x = t * 4.1
            else:
                spd = max(0.0, 15.0 - (t - 0.5) * 10.0)
                brk = 1.0
                x = 2.0 + (t - 0.5) * 3.0
            records.append({
                "sim_time": t,
                "speed_status_kmh": spd,
                "brake": brk,
                "pos_x": x,
                "pos_y": 0.0
            })
        res = self.verifier._verify_service_braking(records, "2026-10-29T00:00:00Z")
        self.assertEqual(res["status"], "PASS")

    def test_emergency_stop_pass(self):
        """Emergency stop command should halt vehicle and engage handbrake."""
        records = []
        for i in range(20):
            t = i * 0.1
            spd = max(0.0, 12.0 - t * 8.0)
            records.append({
                "sim_time": t,
                "brake": 1.0,
                "hand_brake": True,
                "speed_status_kmh": spd,
                "pos_x": t * 1.5,
                "pos_y": 0.0
            })
        res = self.verifier._verify_emergency_stop(records, "2026-10-29T00:00:00Z")
        self.assertEqual(res["status"], "PASS")

    def test_reverse_dynamics_pass(self):
        """Reverse gear throttle producing negative longitudinal velocity should PASS REQ_REV_01."""
        records = [
            {"sim_time": 0.0, "reverse": True, "throttle": 0.3, "vel_x": -0.2},
            {"sim_time": 0.5, "reverse": True, "throttle": 0.3, "vel_x": -0.8},  # -0.8 m/s = 2.88 km/h
            {"sim_time": 1.0, "reverse": True, "throttle": 0.3, "vel_x": -0.9},
        ]
        res = self.verifier._verify_reverse_dynamics(records, "2026-10-29T00:00:00Z")
        self.assertEqual(res["status"], "PASS")

    def test_empty_dataset_not_run(self):
        """An empty dataset must be safely reported as NOT_RUN without exceptions."""
        results = self.verifier.verify_dataset([])
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["status"], "NOT_RUN")
        self.assertFalse(results[0]["data_available"])


if __name__ == "__main__":
    unittest.main()
