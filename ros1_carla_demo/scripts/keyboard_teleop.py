#!/usr/bin/env python3
"""
CARLA ROS 1 Ego Vehicle Keyboard Teleoperation Node.

Publishes CarlaEgoVehicleControl messages to:
    /carla/ego_vehicle/vehicle_control_cmd

Control Mapping:
    W / Up Arrow    : Throttle forward (resets handbrake & brake) / Brake when reversing
    S / Down Arrow  : Brake when moving forward / Reverse throttle when stopped
    A / Left Arrow  : Steer left
    D / Right Arrow : Steer right
    SPACE           : Emergency Stop (brake = 1.0, throttle = 0.0, handbrake = True)
    C               : Center steering (steer = 0.0)
    R               : Toggle reverse mode explicitly
    H               : Toggle handbrake
    Q / ESC         : Exit node safely
"""

import math
import os
import select
import sys
import termios
import threading
import time
import tty

import rospy
from carla_msgs.msg import CarlaEgoVehicleControl, CarlaEgoVehicleStatus
from nav_msgs.msg import Odometry


class CarlaKeyboardTeleop:
    def __init__(self):
        rospy.init_node("carla_keyboard_teleop", anonymous=False)

        self.role_name = rospy.get_param("~role_name", "ego_vehicle")
        self.cmd_topic = f"/carla/{self.role_name}/vehicle_control_cmd"
        self.status_topic = f"/carla/{self.role_name}/vehicle_status"
        self.odom_topic = f"/carla/{self.role_name}/odometry"

        self.pub_rate = rospy.get_param("~rate", 20.0)  # Hz
        self.throttle_step = rospy.get_param("~throttle_step", 0.1)
        self.steer_step = rospy.get_param("~steer_step", 0.05)
        self.brake_step = rospy.get_param("~brake_step", 0.2)

        # Vehicle control state
        self.throttle = 0.0
        self.steer = 0.0
        self.brake = 0.0
        self.hand_brake = False
        self.reverse = False
        self.manual_gear_shift = False
        self.gear = 1

        # Real-time telemetry feedback
        self.current_speed_kmh = 0.0
        self.status_last_received = 0.0
        self.lock = threading.Lock()
        self.running = True

        # Publisher
        self.control_pub = rospy.Publisher(
            self.cmd_topic, CarlaEgoVehicleControl, queue_size=1
        )

        # Subscribers for feedback
        rospy.Subscriber(self.status_topic, CarlaEgoVehicleStatus, self._status_cb)
        rospy.Subscriber(self.odom_topic, Odometry, self._odom_cb)

        # Store terminal settings
        self.settings = termios.tcgetattr(sys.stdin)

    def _status_cb(self, msg):
        with self.lock:
            # msg.velocity is a float32 containing vehicle speed in m/s
            self.current_speed_kmh = float(msg.velocity) * 3.6
            self.status_last_received = time.time()

    def _odom_cb(self, msg):
        with self.lock:
            # Fallback to odometry if CarlaEgoVehicleStatus has not been received recently
            if time.time() - self.status_last_received > 0.5:
                vx = msg.twist.twist.linear.x
                vy = msg.twist.twist.linear.y
                vz = msg.twist.twist.linear.z
                speed_ms = math.sqrt(vx * vx + vy * vy + vz * vz)
                self.current_speed_kmh = speed_ms * 3.6

    def _get_key(self, timeout=0.0):
        rlist, _, _ = select.select([sys.stdin], [], [], timeout)
        key = None
        if rlist:
            key = sys.stdin.read(1)
            if key == "\x1b":
                # Check if this is an ANSI escape sequence (e.g. arrow keys)
                rlist2, _, _ = select.select([sys.stdin], [], [], 0.02)
                if rlist2:
                    seq = sys.stdin.read(2)
                    if seq == "[A":
                        key = "w"  # Up arrow -> W (throttle forward)
                    elif seq == "[B":
                        key = "s"  # Down arrow -> S (brake / reverse)
                    elif seq == "[C":
                        key = "d"  # Right arrow -> D (steer right)
                    elif seq == "[D":
                        key = "a"  # Left arrow -> A (steer left)
                    else:
                        key = None  # Ignore unrecognized escape sequences
                else:
                    # Standalone ESC key pressed
                    key = "\x1b"
        return key

    def _make_bar(self, val, max_val=1.0, length=10):
        ratio = max(0.0, min(1.0, val / max_val))
        filled = int(round(ratio * length))
        return "[" + "█" * filled + "░" * (length - filled) + "]"

    def _make_steer_bar(self, val, length=11):
        # val is [-1.0, 1.0]
        center = length // 2
        pos = int(round(val * center)) + center
        pos = max(0, min(length - 1, pos))
        chars = ["-"] * length
        chars[center] = "|"
        chars[pos] = "●"
        return "[" + "".join(chars) + "]"

    def render_hud(self):
        with self.lock:
            th = self.throttle
            st = self.steer
            br = self.brake
            hb = self.hand_brake
            rev = self.reverse
            spd = self.current_speed_kmh

        gear_str = "REV" if rev else "FWD"
        hb_str = "ON " if hb else "OFF"
        rev_str = "ON " if rev else "OFF"

        # Overwrite in-place from top-left (\033[H) to prevent terminal flickering
        hud = (
            f"\033[H"
            f"╔═══════════════════════════════════════════════════════════════╗\n"
            f"║          CARLA ROS 1 Ego Vehicle Keyboard Controller          ║\n"
            f"╠═══════════════════════════════════════════════════════════════╣\n"
            f"║  Controls:                                                    ║\n"
            f"║    [W] : Throttle Forward     [S] : Brake / Reverse           ║\n"
            f"║    [A] : Steer Left           [D] : Steer Right               ║\n"
            f"║  [SPACE]: Emergency Stop      [C] : Center Steering           ║\n"
            f"║    [R] : Toggle Reverse       [H] : Toggle Handbrake          ║\n"
            f"║    [Q] : Quit Controller      Arrows: Drive / Steer           ║\n"
            f"╠═══════════════════════════════════════════════════════════════╣\n"
            f"║  Vehicle Telemetry:                                           ║\n"
            f"║    Speed:       {spd:6.1f} km/h  | Gear Mode: {gear_str:3s}                   ║\n"
            f"║    Throttle:    {self._make_bar(th)} {th*100:5.1f}%                         ║\n"
            f"║    Steering:    {self._make_steer_bar(st)} {st*100:5.1f}%                         ║\n"
            f"║    Brake:       {self._make_bar(br)} {br*100:5.1f}%                         ║\n"
            f"║    Handbrake:   {hb_str}         | Reverse:   {rev_str}                  ║\n"
            f"╠═══════════════════════════════════════════════════════════════╣\n"
            f"║  Topic: {self.cmd_topic:<47s} ║\n"
            f"╚═══════════════════════════════════════════════════════════════╝\n"
        )
        sys.stdout.write(hud)
        sys.stdout.flush()

    def process_key(self, key):
        if not key:
            return

        with self.lock:
            # Quit safely
            if key in ["q", "Q", "\x1b", "\x03"]:  # q, ESC, Ctrl+C
                self.running = False
                return

            # W = Throttle forward. Releases handbrake and service brake.
            elif key in ["w", "W"]:
                if self.reverse:
                    # In reverse mode: if moving backward, brake first
                    if self.current_speed_kmh > 1.0:
                        self.throttle = 0.0
                        self.brake = min(1.0, self.brake + self.brake_step)
                    else:
                        # Vehicle stopped in reverse: switch to forward and accelerate
                        self.reverse = False
                        self.brake = 0.0
                        self.hand_brake = False
                        self.throttle = self.throttle_step
                else:
                    # Forward mode: release brakes unconditionally and accelerate
                    self.hand_brake = False
                    self.brake = 0.0
                    self.throttle = min(1.0, self.throttle + self.throttle_step)

            # S = Brake while moving forward / Allow reverse when stopped.
            elif key in ["s", "S"]:
                if self.reverse:
                    # In reverse mode: accelerate backward if handbrake is not engaged
                    if not self.hand_brake:
                        self.brake = 0.0
                        self.throttle = min(1.0, self.throttle + self.throttle_step)
                else:
                    # In forward mode:
                    if self.throttle > 0.0 or self.current_speed_kmh > 1.0:
                        # Actively driving forward: cut throttle immediately and apply brake
                        self.throttle = 0.0
                        self.brake = min(1.0, self.brake + self.brake_step)
                    else:
                        # Vehicle is stopped (speed <= 1.0 km/h)
                        if self.hand_brake:
                            # Do not reverse if handbrake is engaged
                            pass
                        elif self.brake > 0.0:
                            # Vehicle was held by service brake: clear brake first
                            self.brake = 0.0
                        else:
                            # Stopped and brake clear: shift to reverse and accelerate
                            self.reverse = True
                            self.brake = 0.0
                            self.throttle = self.throttle_step

            # A = Steer Left (CARLA convention: negative = Left)
            elif key in ["a", "A"]:
                self.steer = max(-1.0, self.steer - self.steer_step)

            # D = Steer Right (CARLA convention: positive = Right)
            elif key in ["d", "D"]:
                self.steer = min(1.0, self.steer + self.steer_step)

            # SPACE = Emergency Brake / Stop
            elif key == " ":
                self.throttle = 0.0
                self.brake = 1.0
                self.steer = 0.0
                self.hand_brake = True

            # C = Center Steering
            elif key in ["c", "C"]:
                self.steer = 0.0

            # R = Explicit Reverse Toggle
            elif key in ["r", "R"]:
                self.reverse = not self.reverse
                self.throttle = 0.0
                self.brake = 0.0

            # H = Toggle handbrake.
            # Engaging: cuts throttle so handbrake takes effect immediately.
            # Releasing: does NOT apply throttle — driver must press W.
            elif key in ["h", "H"]:
                self.hand_brake = not self.hand_brake
                if self.hand_brake:
                    self.throttle = 0.0
                    self.brake = 0.0

    def publish_control(self):
        cmd = CarlaEgoVehicleControl()
        cmd.header.stamp = rospy.Time.now()

        with self.lock:
            cmd.throttle = float(max(0.0, min(1.0, self.throttle)))
            cmd.steer = float(max(-1.0, min(1.0, self.steer)))
            cmd.brake = float(max(0.0, min(1.0, self.brake)))
            cmd.hand_brake = bool(self.hand_brake)
            cmd.reverse = bool(self.reverse)
            cmd.gear = int(self.gear)
            cmd.manual_gear_shift = bool(self.manual_gear_shift)

        self.control_pub.publish(cmd)

    def run(self):
        rospy.loginfo(f"Starting keyboard teleop on {self.cmd_topic}")
        rate = rospy.Rate(self.pub_rate)

        # Clear screen once at startup
        sys.stdout.write("\033[2J\033[H")
        sys.stdout.flush()

        last_hud_update = time.time()

        try:
            tty.setraw(sys.stdin.fileno())
            while not rospy.is_shutdown() and self.running:
                key = self._get_key(timeout=0.0)
                self.process_key(key)

                # Gradually return steering to centre when A/D are released.
                if key not in ["a", "A", "d", "D"]:
                    with self.lock:
                        if self.steer > 0.0:
                            self.steer = max(0.0, self.steer - self.steer_step)
                        elif self.steer < 0.0:
                            self.steer = min(0.0, self.steer + self.steer_step)

                self.publish_control()

                now = time.time()
                if now - last_hud_update >= 0.1:  # 10 Hz HUD refresh
                    self.render_hud()
                    last_hud_update = now

                rate.sleep()

        finally:
            # Restore terminal
            termios.tcsetattr(sys.stdin, termios.TCSADRAIN, self.settings)
            # Send stop command before leaving and flush over network
            try:
                stop_cmd = CarlaEgoVehicleControl()
                stop_cmd.header.stamp = rospy.Time.now()
                stop_cmd.throttle = 0.0
                stop_cmd.brake = 1.0
                stop_cmd.hand_brake = True
                stop_cmd.reverse = False
                self.control_pub.publish(stop_cmd)
                rospy.sleep(0.1)
            except Exception:
                pass
            print("\nKeyboard teleop stopped. Vehicle halted safely.")


if __name__ == "__main__":
    teleop = CarlaKeyboardTeleop()
    teleop.run()
