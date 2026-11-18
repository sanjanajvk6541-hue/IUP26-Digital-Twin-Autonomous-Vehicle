#!/usr/bin/env python3
"""
Automated Test Runner & Reporting Engine.
Digital Twin Assisted Validation Framework for Autonomous Vehicle Functional Verification.

Orchestrates and executes:
  1. Static Verification Checks (XML launch syntax, JSON ego vehicle schema, Python bytecode compilation)
  2. Unit Tests (FunctionalVerifier assertion logic, synthetic data handling, edge cases)
  3. Replay Verification (evaluating existing recorded digital twin telemetry logs)
  4. Live Simulation Verification (live CARLA topics & automated maneuver execution when online)

Outputs:
  - Structured JSON test report: reports/verification_report_<timestamp>.json
  - Concise Markdown summary:    reports/verification_summary_<timestamp>.md
  - Color-coded terminal summary table

Usage:
  source ~/Downloads/IUP26_SV/ros1_carla_demo/set_env.sh
  python3 scripts/automated_test_runner.py [--mode {static,unit,replay,live,all}] [--log <csv_path>]
"""

import argparse
import glob
import json
import os
import subprocess
import sys
import time
import xml.etree.ElementTree as ET

# Try importing rospy and functional verifier
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from functional_verifier import FunctionalVerifier


class AutomatedTestRunner:
    def __init__(self, project_root=None, output_dir=None):
        if project_root is None:
            project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.project_root = project_root

        if output_dir is None:
            output_dir = os.path.join(self.project_root, "reports")
        self.output_dir = output_dir
        os.makedirs(self.output_dir, exist_ok=True)

        self.verifier = FunctionalVerifier(
            os.path.join(self.project_root, "config", "verification_config.yaml")
        )
        self.all_results = []

    def run_static_checks(self):
        """Perform static linting, schema validation, and Python compilation."""
        print("\n" + "=" * 75)
        print(" [PHASE 1] Static Verification & Configuration Checks")
        print("=" * 75)
        static_results = []
        now_iso = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

        # 1. Check Python syntax compilation of all project scripts
        scripts_dir = os.path.join(self.project_root, "scripts")
        py_files = glob.glob(os.path.join(scripts_dir, "*.py"))

        for py in sorted(py_files):
            fname = os.path.basename(py)
            test_id = f"STATIC_SYNTAX_{fname.replace('.py', '').upper()}"
            res = subprocess.run([sys.executable, "-m", "py_compile", py], capture_output=True, text=True)
            passed = (res.returncode == 0)
            static_results.append({
                "test_id": test_id,
                "name": f"Syntax Compilation: {fname}",
                "category": "STATIC_CHECK",
                "status": "PASS" if passed else "FAIL",
                "observed_value": "Exit Code 0" if passed else f"Exit Code {res.returncode}",
                "threshold": "Exit Code == 0 (Valid Bytecode)",
                "timestamp": now_iso,
                "data_available": True,
                "details": "Compiled cleanly with Python 3.8 environment." if passed else res.stderr.strip()
            })

        # 2. Check JSON configuration schema (ego_vehicle.json)
        json_path = os.path.join(self.project_root, "config", "ego_vehicle.json")
        try:
            with open(json_path, "r") as f:
                data = json.load(f)
            objects = data.get("objects", [])
            has_vehicle = any(obj.get("type", "").startswith("vehicle") for obj in objects)
            passed = has_vehicle and len(objects) >= 2
            obs = f"{len(objects)} actors defined, vehicle present: {has_vehicle}"
            static_results.append({
                "test_id": "STATIC_CFG_EGO_VEHICLE",
                "name": "Ego Vehicle JSON Config Schema",
                "category": "STATIC_CHECK",
                "status": "PASS" if passed else "FAIL",
                "observed_value": obs,
                "threshold": "Valid JSON, objects >= 2, vehicle.* present",
                "timestamp": now_iso,
                "data_available": True,
                "details": f"Found valid JSON definition with {len(objects)} actors." if passed else "Invalid schema or missing vehicle."
            })
        except Exception as e:
            static_results.append({
                "test_id": "STATIC_CFG_EGO_VEHICLE",
                "name": "Ego Vehicle JSON Config Schema",
                "category": "STATIC_CHECK",
                "status": "FAIL",
                "observed_value": f"Error: {e}",
                "threshold": "Valid JSON file",
                "timestamp": now_iso,
                "data_available": True,
                "details": str(e)
            })

        # 3. Check XML launch files validity
        launch_dir = os.path.join(self.project_root, "launch")
        launch_files = glob.glob(os.path.join(launch_dir, "*.launch"))
        for lf in sorted(launch_files):
            fname = os.path.basename(lf)
            test_id = f"STATIC_XML_{fname.replace('.launch', '').upper()}"
            try:
                ET.parse(lf)
                passed = True
                err = "Valid XML structure."
            except Exception as e:
                passed = False
                err = str(e)

            static_results.append({
                "test_id": test_id,
                "name": f"Launch XML Validation: {fname}",
                "category": "STATIC_CHECK",
                "status": "PASS" if passed else "FAIL",
                "observed_value": "XML Well-Formed" if passed else f"Parse Error: {err}",
                "threshold": "Well-formed XML document",
                "timestamp": now_iso,
                "data_available": True,
                "details": err
            })

        for r in static_results:
            print(f"  [{r['status']:<4}] {r['name']:<40} : {r['observed_value']}")

        self.all_results.extend(static_results)
        return static_results

    def run_unit_tests(self):
        """Execute Python unit test suite."""
        print("\n" + "=" * 75)
        print(" [PHASE 2] Unit Test Suite (Offline Verification Algorithms)")
        print("=" * 75)
        now_iso = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        unit_test_script = os.path.join(self.project_root, "tests", "test_verification_suite.py")

        if not os.path.exists(unit_test_script):
            res_item = {
                "test_id": "UNIT_SUITE_RUNNER",
                "name": "Unit Test Suite Execution",
                "category": "UNIT_TEST",
                "status": "NOT_RUN",
                "observed_value": "Script missing",
                "threshold": "All test assertions pass",
                "timestamp": now_iso,
                "data_available": False,
                "details": f"File not found: {unit_test_script}"
            }
            self.all_results.append(res_item)
            return [res_item]

        res = subprocess.run([sys.executable, unit_test_script], capture_output=True, text=True)
        passed = (res.returncode == 0)

        # Parse test count from stderr (unittest writes to stderr)
        output_text = res.stdout + res.stderr
        details = output_text.strip().split("\n")[-1] if output_text.strip() else ""

        res_item = {
            "test_id": "UNIT_SUITE_ALL",
            "name": "Verifier & Logger Unit Test Suite",
            "category": "UNIT_TEST",
            "status": "PASS" if passed else "FAIL",
            "observed_value": "All assertions PASSED" if passed else f"Failure: {details}",
            "threshold": "Exit code == 0 (All assertions pass)",
            "timestamp": now_iso,
            "data_available": True,
            "details": output_text.strip()
        }
        print(f"  [{res_item['status']:<4}] {res_item['name']:<40} : {res_item['observed_value']}")
        self.all_results.append(res_item)
        return [res_item]

    def run_replay_verification(self, log_path):
        """Verify an existing recorded telemetry log file."""
        print("\n" + "=" * 75)
        print(f" [PHASE 3] Telemetry Replay Verification ({os.path.basename(log_path)})")
        print("=" * 75)

        if not os.path.exists(log_path):
            now_iso = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
            res = [{
                "test_id": "REPLAY_LOG_FILE",
                "name": "Replay Log Availability",
                "category": "REPLAY",
                "status": "NOT_RUN",
                "observed_value": "File not found",
                "threshold": "Valid CSV/JSON file path",
                "timestamp": now_iso,
                "data_available": False,
                "details": f"Log file not found: {log_path}"
            }]
            self.all_results.extend(res)
            return res

        if log_path.endswith(".json"):
            with open(log_path, "r") as f:
                data = json.load(f)
            records = data.get("records", [])
            metadata = data.get("metadata", {})
        else:
            records = self.verifier.load_records_from_csv(log_path)
            metadata = {}

        results = self.verifier.verify_dataset(records, metadata)
        for r in results:
            print(f"  [{r['status']:<7}] {r['name']:<40} : {r['observed_value']}")

        self.all_results.extend(results)
        return results

    def check_live_simulator_status(self):
        """Check if CARLA bridge is actively publishing vehicle topics."""
        try:
            env_script = os.path.join(self.project_root, "set_env.sh")
            res = subprocess.run(
                ["bash", "-c", f"source {env_script} >/dev/null 2>&1 && rostopic info /carla/ego_vehicle/odometry 2>/dev/null"],
                capture_output=True,
                text=True,
                timeout=4
            )
            out = res.stdout
            if "Publishers:" in out and "Publishers: None" not in out:
                return True
            return False
        except Exception:
            return False

    def run_live_simulation_tests(self):
        """Run or report live simulation tests."""
        print("\n" + "=" * 75)
        print(" [PHASE 4] Live Simulation Dynamic Verification")
        print("=" * 75)
        now_iso = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

        is_online = self.check_live_simulator_status()

        if not is_online:
            print("  [-] CARLA ROS Bridge is currently offline or vehicle not spawned.")
            print("  [*] Registering live maneuver requirements as NOT_RUN (Pending Live CARLA Run).")

            reqs = self.verifier.config.get("functional_requirements", {})
            live_results = []
            for req_id, req in reqs.items():
                res = {
                    "test_id": req_id,
                    "name": req.get("name", req_id),
                    "category": req.get("category", "LIVE_SIMULATION"),
                    "status": "NOT_RUN",
                    "observed_value": "Simulator offline",
                    "threshold": f"Evaluation per {req_id} criteria",
                    "timestamp": now_iso,
                    "data_available": False,
                    "details": "Requires active CARLA 0.9.14 simulator and carla_demo.launch running."
                }
                live_results.append(res)
                print(f"  [{res['status']:<7}] {res['name']:<40} : {res['observed_value']}")

            self.all_results.extend(live_results)
            return live_results
        else:
            print("  [+] CARLA ROS Bridge is ONLINE! Collecting dynamic telemetry...")
            # If online, run data collection and verify
            from digital_twin_logger import DigitalTwinLogger
            import rospy

            is_init = False
            try:
                is_init = rospy.core.is_initialized()
            except Exception:
                is_init = not rospy.is_shutdown() and rospy.get_name() != "/unnamed"

            if not is_init:
                rospy.init_node("automated_test_live_runner", anonymous=True)

            logger = DigitalTwinLogger(output_dir=os.path.join(self.project_root, "data", "logs"))
            logger.start_recording()
            print("  [*] Recording 5.0 seconds of live vehicle telemetry...")

            rate = rospy.Rate(20)
            start_time = time.time()
            while time.time() - start_time < 5.0 and not rospy.is_shutdown():
                logger.sample_snapshot()
                rate.sleep()
            logger.stop_recording()
            csv_path, json_path = logger.export_data()

            if json_path and os.path.exists(json_path):
                with open(json_path, "r") as f:
                    payload = json.load(f)
                records = payload.get("records", logger.records)
                metadata = payload.get("metadata", {})
                results = self.verifier.verify_dataset(records, metadata)
            else:
                results = self.verifier.verify_dataset(logger.records)
            for r in results:
                print(f"  [{r['status']:<7}] {r['name']:<40} : {r['observed_value']}")

            self.all_results.extend(results)
            return results

    def generate_reports(self, base_name=None):
        """Generate structured JSON report and Markdown summary."""
        if base_name is None:
            base_name = f"verification_report_{time.strftime('%Y%m%d_%H%M%S')}"

        json_file = os.path.join(self.output_dir, f"{base_name}.json")
        md_file = os.path.join(self.output_dir, f"{base_name}.md")

        counts = {"PASS": 0, "FAIL": 0, "NOT_RUN": 0}
        for r in self.all_results:
            st = r.get("status", "NOT_RUN")
            counts[st] = counts.get(st, 0) + 1

        total = len(self.all_results)
        timestamp = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

        # 1. JSON Report
        payload = {
            "summary": {
                "timestamp": timestamp,
                "total_tests": total,
                "passed": counts.get("PASS", 0),
                "failed": counts.get("FAIL", 0),
                "not_run": counts.get("NOT_RUN", 0),
                "pass_rate_pct": round((counts.get("PASS", 0) / max(total - counts.get("NOT_RUN", 0), 1)) * 100, 1),
            },
            "results": self.all_results
        }

        with open(json_file, "w") as f:
            json.dump(payload, f, indent=2)

        # 2. Markdown Report
        md_content = [
            f"# Digital Twin Functional Verification Report",
            f"",
            f"**Execution Timestamp:** `{timestamp}`  ",
            f"**Project:** Digital Twin Assisted Validation Framework for Autonomous Vehicle Functional Verification  ",
            f"**Environment:** CARLA 0.9.14 | ROS 1 Noetic | Ubuntu 20.04  ",
            f"",
            f"## Summary Overview",
            f"",
            f"| Metric | Count | Ratio |",
            f"| :--- | :---: | :---: |",
            f"| **Total Checks** | `{total}` | 100% |",
            f"| **Passed (Verified)** | `{counts.get('PASS', 0)}` | {counts.get('PASS', 0)/max(total,1)*100:.1f}% |",
            f"| **Failed** | `{counts.get('FAIL', 0)}` | {counts.get('FAIL', 0)/max(total,1)*100:.1f}% |",
            f"| **Not Run (Pending Live Sim)** | `{counts.get('NOT_RUN', 0)}` | {counts.get('NOT_RUN', 0)/max(total,1)*100:.1f}% |",
            f"",
            f"## Detailed Results Table",
            f"",
            f"| Test ID | Requirement / Check | Category | Status | Observed Value | Threshold |",
            f"| :--- | :--- | :--- | :---: | :--- | :--- |"
        ]

        for r in self.all_results:
            badge = "PASSED" if r["status"] == "PASS" else ("FAILED" if r["status"] == "FAIL" else "NOT RUN")
            md_content.append(
                f"| `{r['test_id']}` | {r['name']} | `{r['category']}` | **{badge}** | `{r['observed_value']}` | `{r['threshold']}` |"
            )

        md_content.append("")
        md_content.append("---")
        md_content.append("*Report generated automatically by `automated_test_runner.py`.*")

        with open(md_file, "w") as f:
            f.write("\n".join(md_content))

        print("\n" + "=" * 75)
        print(" [SUMMARY] Verification Execution Summary")
        print("=" * 75)
        print(f"  TOTAL CHECKS : {total}")
        print(f"  PASSED       : {counts.get('PASS', 0)}")
        print(f"  FAILED       : {counts.get('FAIL', 0)}")
        print(f"  NOT RUN      : {counts.get('NOT_RUN', 0)}")
        print(f"\n  Reports Generated:")
        print(f"    JSON : {json_file}")
        print(f"    MD   : {md_file}")
        print("=" * 75 + "\n")

        return json_file, md_file


def main():
    parser = argparse.ArgumentParser(description="Automated Test Runner for Digital Twin Verification")
    parser.add_argument("--mode", choices=["static", "unit", "replay", "live", "all"], default="all", help="Execution mode")
    parser.add_argument("--log", default=None, help="Path to telemetry log file for replay mode")
    parser.add_argument("--out-dir", default=None, help="Output directory for reports")
    args = parser.parse_args()

    runner = AutomatedTestRunner(output_dir=args.out_dir)

    if args.mode in ("static", "all"):
        runner.run_static_checks()

    if args.mode in ("unit", "all"):
        runner.run_unit_tests()

    if args.mode in ("replay", "all") and args.log:
        runner.run_replay_verification(args.log)

    if args.mode in ("live", "all"):
        runner.run_live_simulation_tests()

    runner.generate_reports()


if __name__ == "__main__":
    main()
