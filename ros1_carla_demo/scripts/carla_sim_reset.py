#!/usr/bin/env python3
"""
CARLA Simulation Reset and Diagnostic Utility.

Restores the CARLA simulator to a clean, responsive state by:
  1. Connecting to CARLA on localhost:2000.
  2. Disabling synchronous mode (unfreezes simulator window if left paused).
  3. Removing orphaned simulation actors/vehicles if requested.
  4. Purging stale ROS master node registrations (rosnode cleanup).
  5. Verifying system readiness for fresh experiment execution.

Usage:
  source ~/Downloads/IUP26_SV/ros1_carla_demo/set_env.sh
  python3 scripts/carla_sim_reset.py [--clean-actors] [--host localhost] [--port 2000]
"""

import argparse
import os
import subprocess
import sys
import time

try:
    import carla
except ImportError:
    import glob
    import os
    carla_root = os.environ.get("CARLA_ROOT", "/home/slam/carla")
    matches = glob.glob(os.path.join(carla_root, "PythonAPI/carla/dist/carla-*.egg"))
    if matches:
        sys.path.append(matches[0])
    try:
        import carla
    except ImportError:
        carla = None


def check_and_reset_carla(host="localhost", port=2000, timeout=3.0, clean_actors=False):
    print(f"\n[1/3] Checking CARLA Simulator on {host}:{port}...")
    if carla is None:
        print("  [-] Python CARLA API not found. Please source set_env.sh first.")
        return False

    try:
        client = carla.Client(host, port)
        client.set_timeout(timeout)
        world = client.get_world()
        map_name = world.get_map().name
        print(f"  [+] CARLA connection active! Current Map: {map_name}")

        # Check and reset synchronous mode to False to prevent simulator freeze
        settings = world.get_settings()
        if settings.synchronous_mode:
            print("  [!] CARLA was in SYNCHRONOUS mode (paused/waiting for ticks).")
            settings.synchronous_mode = False
            world.apply_settings(settings)
            print("  [+] Successfully restored ASYNCHRONOUS mode. Simulator window unpaused.")
        else:
            print("  [+] CARLA is in ASYNCHRONOUS mode (running smoothly).")

        actors = world.get_actors()
        vehicles = actors.filter("vehicle.*")
        print(f"  [+] Active Actors: {len(actors)} total, {len(vehicles)} vehicle(s)")

        if clean_actors and len(vehicles) > 0:
            print(f"  [*] Cleaning up {len(vehicles)} orphaned vehicle(s)...")
            for v in vehicles:
                try:
                    v.destroy()
                except Exception:
                    pass
            print("  [+] Orphaned vehicles removed.")

        return True
    except Exception as e:
        print(f"  [-] Could not connect to CARLA at {host}:{port}: {e}")
        print("      Note: CARLA might not be running yet. Start it via ./CarlaUE4.sh -quality-level=Low")
        return False


def purge_stale_ros_nodes():
    print("\n[2/3] Checking ROS Master & Purging Zombie Nodes...")
    try:
        proj_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        set_env = os.path.join(proj_root, "set_env.sh")
        res = subprocess.run(
            ["bash", "-c", f"source {set_env} >/dev/null 2>&1 && yes | rosnode cleanup"],
            capture_output=True,
            text=True,
            timeout=10
        )
        for line in res.stdout.strip().split("\n"):
            if "Unregistering" in line or "Unable to contact" in line:
                print(f"  [*] {line.strip()}")
        print("  [+] ROS node cleanup completed.")
        return True
    except Exception as e:
        print(f"  [-] rosnode cleanup check failed: {e}")
        return False


def print_system_summary(carla_ok):
    print("\n[3/3] Environment Status Summary:")
    print(f"  - CARLA Server (2000): {'ONLINE' if carla_ok else 'OFFLINE'}")
    
    # Check roscore
    try:
        roscore_check = subprocess.run(["pgrep", "-f", "roscore"], capture_output=True, text=True)
        roscore_running = bool(roscore_check.stdout.strip())
        print(f"  - ROS Core (11311)   : {'ONLINE (PID ' + roscore_check.stdout.strip().split()[0] + ')' if roscore_running else 'OFFLINE'}")
    except Exception:
        print("  - ROS Core (11311)   : UNKNOWN")

    print("\nRecommended Next Steps:")
    if not carla_ok:
        print("  1. Launch CARLA: cd /home/slam/carla && ./CarlaUE4.sh -quality-level=Low")
    print("  2. Launch Bridge & Vehicle: roslaunch ros1_carla_demo carla_demo.launch")
    print("  3. Run Verification Tests:  python3 scripts/automated_test_runner.py --mode all\n")


def main():
    parser = argparse.ArgumentParser(description="CARLA Simulation Reset and Diagnostic Utility")
    parser.add_argument("--host", default="localhost", help="CARLA host IP")
    parser.add_argument("--port", type=int, default=2000, help="CARLA RPC port")
    parser.add_argument("--timeout", type=float, default=3.0, help="Connection timeout in seconds")
    parser.add_argument("--clean-actors", action="store_true", help="Destroy orphaned vehicles in CARLA")
    args = parser.parse_args()

    print("==================================================================")
    print("      CARLA + ROS 1 Noetic Simulation Reset & Health Utility       ")
    print("==================================================================")

    carla_ok = check_and_reset_carla(args.host, args.port, args.timeout, args.clean_actors)
    purge_stale_ros_nodes()
    print_system_summary(carla_ok)


if __name__ == "__main__":
    main()
