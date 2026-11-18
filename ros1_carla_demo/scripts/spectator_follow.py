#!/usr/bin/env python3
"""
CARLA Spectator Camera Follow Utility.

Finds the vehicle with role_name="ego_vehicle" and continuously positions
the CARLA spectator camera behind and above it so the operator can view
and drive the vehicle in the main CARLA simulator window.

Usage:
    source ~/Downloads/IUP26_SV/ros1_carla_demo/set_env.sh
    python3 ~/Downloads/IUP26_SV/ros1_carla_demo/scripts/spectator_follow.py
"""

import argparse
import math
import sys
import time

try:
    import carla
except ImportError:
    # Try adding CARLA egg from standard path if not yet in PYTHONPATH
    import glob
    import os
    carla_root = os.environ.get("CARLA_ROOT", "/home/slam/carla")
    egg_matches = glob.glob(os.path.join(carla_root, "PythonAPI/carla/dist/carla-*.egg"))
    if egg_matches:
        sys.path.append(egg_matches[0])
    try:
        import carla
    except ImportError:
        print("ERROR: Could not import 'carla'. Please source set_env.sh first.")
        sys.exit(1)


def find_ego_vehicle(world, role_name="ego_vehicle"):
    """Search active CARLA actors for the vehicle matching role_name."""
    for actor in world.get_actors().filter("vehicle.*"):
        if actor.attributes.get("role_name") == role_name:
            return actor
    return None


def run_spectator_follow():
    parser = argparse.ArgumentParser(
        description="Make CARLA spectator camera follow the ego vehicle."
    )
    parser.add_argument("--host", default="localhost", help="CARLA host IP (default: localhost)")
    parser.add_argument("--port", type=int, default=2000, help="CARLA RPC port (default: 2000)")
    parser.add_argument("--role-name", default="ego_vehicle", help="Vehicle role_name to follow (default: ego_vehicle)")
    parser.add_argument("--distance", type=float, default=7.5, help="Camera distance behind vehicle in meters (default: 7.5)")
    parser.add_argument("--height", type=float, default=3.5, help="Camera height above vehicle in meters (default: 3.5)")
    parser.add_argument("--pitch", type=float, default=-15.0, help="Camera downward tilt angle in degrees (default: -15.0)")
    parser.add_argument("--rate", type=float, default=30.0, help="Camera update rate in Hz (default: 30.0)")
    args = parser.parse_args()

    print(f"Connecting to CARLA at {args.host}:{args.port}...")
    try:
        client = carla.Client(args.host, args.port)
        client.set_timeout(10.0)
        world = client.get_world()
        spectator = world.get_spectator()
    except Exception as e:
        print(f"ERROR: Failed to connect to CARLA at {args.host}:{args.port} - {e}")
        sys.exit(1)

    print(f"Connected! Target vehicle role_name: '{args.role_name}'")
    print(f"Camera offset: {args.distance:.1f}m behind, {args.height:.1f}m above, pitch: {args.pitch:.1f}°")
    print("Press Ctrl+C to stop following.\n")

    sleep_time = 1.0 / max(1.0, args.rate)
    vehicle = None

    try:
        while True:
            # 1. Locate vehicle or detect respawn
            if vehicle is None or not vehicle.is_alive:
                vehicle = find_ego_vehicle(world, args.role_name)
                if vehicle is None:
                    sys.stdout.write(f"\rWaiting for vehicle with role_name='{args.role_name}' to spawn...   ")
                    sys.stdout.flush()
                    time.sleep(0.5)
                    continue
                else:
                    print(f"\n[+] Tracking ego vehicle (ID: {vehicle.id}, Type: {vehicle.type_id})")

            # 2. Get current vehicle transform
            try:
                veh_transform = vehicle.get_transform()
            except RuntimeError:
                # Vehicle was destroyed or respawned
                vehicle = None
                continue

            fwd_vec = veh_transform.get_forward_vector()

            # 3. Calculate camera location: behind and above the vehicle.
            #    We step BACK along the vehicle's forward vector, then lift in Z.
            #    cam = vehicle_pos  -  distance * forward_unit  +  height * Z
            cam_x = veh_transform.location.x - args.distance * fwd_vec.x
            cam_y = veh_transform.location.y - args.distance * fwd_vec.y
            cam_z = veh_transform.location.z + args.height
            cam_loc = carla.Location(x=cam_x, y=cam_y, z=cam_z)

            # 4. Orient camera TO LOOK TOWARD the vehicle and the road ahead.
            #    Because the camera is placed BEHIND the vehicle along its forward axis,
            #    it must share the vehicle's yaw to face the rear of the car and look forward.
            #
            #    For pitch: the camera is `height` metres above the vehicle
            #    and `distance` metres behind it horizontally. We tilt it
            #    downward by the angle whose tangent is height/distance so it
            #    points straight at the vehicle's centre.
            cam_yaw = veh_transform.rotation.yaw
            cam_pitch = -math.degrees(math.atan2(args.height, args.distance))

            cam_rot = carla.Rotation(
                pitch=cam_pitch,
                yaw=cam_yaw,
                roll=0.0
            )

            # 5. Update CARLA spectator
            spectator.set_transform(carla.Transform(cam_loc, cam_rot))

            time.sleep(sleep_time)

    except KeyboardInterrupt:
        print("\nSpectator follow stopped.")


if __name__ == "__main__":
    run_spectator_follow()
