#!/usr/bin/env python3
"""
CARLA ROS 1 Modular Vehicle Control Publisher.

Publishes CarlaEgoVehicleControl messages to:
    /carla/ego_vehicle/vehicle_control_cmd

Can be used programmatically or from CLI to send fixed or ramped commands:
    python3 vehicle_control_publisher.py --throttle 0.4 --steer 0.0 --duration 5.0
"""

import argparse
import sys
import time

import rospy
from carla_msgs.msg import CarlaEgoVehicleControl, CarlaEgoVehicleStatus


def run_publisher():
    parser = argparse.ArgumentParser(description="Publish CARLA ego vehicle control commands.")
    parser.add_argument("--role-name", default="ego_vehicle", help="Ego vehicle role name")
    parser.add_argument("--throttle", type=float, default=0.3, help="Throttle [0.0 - 1.0]")
    parser.add_argument("--steer", type=float, default=0.0, help="Steering [-1.0 - 1.0]")
    parser.add_argument("--brake", type=float, default=0.0, help="Brake [0.0 - 1.0]")
    parser.add_argument("--reverse", action="store_true", help="Drive in reverse")
    parser.add_argument("--hand-brake", action="store_true", help="Apply handbrake")
    parser.add_argument("--duration", type=float, default=5.0, help="Command duration in seconds (0 = indefinite)")
    parser.add_argument("--rate", type=float, default=20.0, help="Publish rate in Hz")
    args = parser.parse_args(rospy.myargv()[1:])

    rospy.init_node("carla_vehicle_control_publisher", anonymous=True)
    topic = f"/carla/{args.role_name}/vehicle_control_cmd"
    pub = rospy.Publisher(topic, CarlaEgoVehicleControl, queue_size=1)

    rospy.loginfo(f"Publishing to {topic}: throttle={args.throttle}, steer={args.steer}, brake={args.brake}, reverse={args.reverse}")
    rospy.loginfo(f"Duration: {args.duration}s (rate: {args.rate} Hz)")

    rate = rospy.Rate(args.rate)
    start_time = time.time()

    cmd = CarlaEgoVehicleControl()
    cmd.throttle = max(0.0, min(1.0, args.throttle))
    cmd.steer = max(-1.0, min(1.0, args.steer))
    cmd.brake = max(0.0, min(1.0, args.brake))
    cmd.reverse = args.reverse
    cmd.hand_brake = args.hand_brake
    cmd.gear = 1

    try:
        while not rospy.is_shutdown():
            cmd.header.stamp = rospy.Time.now()
            pub.publish(cmd)

            if args.duration > 0 and (time.time() - start_time) >= args.duration:
                rospy.loginfo("Duration reached. Stopping vehicle...")
                break

            rate.sleep()

    finally:
        # Send safe stop command
        stop_cmd = CarlaEgoVehicleControl()
        stop_cmd.header.stamp = rospy.Time.now()
        stop_cmd.throttle = 0.0
        stop_cmd.brake = 1.0
        stop_cmd.hand_brake = True
        pub.publish(stop_cmd)
        rospy.sleep(0.1)
        rospy.loginfo("Vehicle halted safely.")


if __name__ == "__main__":
    run_publisher()
