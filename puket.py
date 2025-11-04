#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ITU Rover Keyboard Control Assignment
"""

import threading
import time
import rospy
from geometry_msgs.msg import Twist
from pynput import keyboard  # pip3 install pynput


class KeyboardTeleop:
    def __init__(self):
        self.linear_speed = rospy.get_param("~linear_speed", 0.2)
        self.angular_speed = rospy.get_param("~angular_speed", 0.8)
        self.run_seconds = rospy.get_param("~run_seconds", 60)
        self.rate_hz = rospy.get_param("~rate_hz", 10)

        self.pub = rospy.Publisher("/cmd_vel", Twist, queue_size=10)

        self.current_mode = "stop"
        self.mode_lock = threading.Lock()
        self.start_time = time.time()

        rospy.loginfo("Node started. Use W/A/S/D to move, SPACE to stop, ESC to exit.")
        rospy.loginfo(f"Time limit: {self.run_seconds} seconds.")

        self.listener = keyboard.Listener(on_press=self.on_press, on_release=self.on_release)
        self.listener.daemon = True
        self.listener.start()

    def on_press(self, key):
        try:
            k = key.char.lower()
        except AttributeError:
            k = None
        new_mode = None

        if k == 'w':
            new_mode = "forward"
        elif k == 's':
            new_mode = "backward"
        elif k == 'a':
            new_mode = "left"
        elif k == 'd':
            new_mode = "right"

        if key == keyboard.Key.space:
            new_mode = "stop"
        if key == keyboard.Key.esc:
            rospy.loginfo("ESC pressed. Shutting down...")
            self.safe_stop()
            rospy.signal_shutdown("ESC pressed")
            return False

        if new_mode:
            with self.mode_lock:
                if new_mode != self.current_mode:
                    self.current_mode = new_mode
                    self._log_mode_change(new_mode)

    def on_release(self, key):
        try:
            k = key.char.lower()
        except AttributeError:
            k = None
        if k in ['w', 'a', 's', 'd']:
            with self.mode_lock:
                self.current_mode = "stop"
                self._log_mode_change("stop")

    def _log_mode_change(self, mode):
        messages = {
            "forward": "Started moving forward.",
            "backward": "Started moving backward.",
            "left": "Started rotating left.",
            "right": "Started rotating right.",
            "stop": "Stopped."
        }
        rospy.loginfo(messages.get(mode, f"Changed mode: {mode}"))

    def spin(self):
        rate = rospy.Rate(self.rate_hz)
        while not rospy.is_shutdown():
            elapsed = time.time() - self.start_time
            if elapsed >= self.run_seconds:
                rospy.loginfo("Time limit reached. Stopping...")
                self.safe_stop()
                rospy.signal_shutdown("Time limit reached")
                break

            twist = Twist()
            with self.mode_lock:
                mode = self.current_mode
                if mode == "forward":
                    twist.linear.x = self.linear_speed
                elif mode == "backward":
                    twist.linear.x = -self.linear_speed
                elif mode == "left":
                    twist.angular.z = self.angular_speed
                elif mode == "right":
                    twist.angular.z = -self.angular_speed

            self.pub.publish(twist)
            rate.sleep()

    def safe_stop(self):
        stop_msg = Twist()
        for _ in range(3):
            self.pub.publish(stop_msg)
            time.sleep(0.05)


def main():
    rospy.init_node("reactive_robot_teleop", anonymous=False)
    teleop = KeyboardTeleop()
    rospy.on_shutdown(teleop.safe_stop)
    teleop.spin()


if __name__ == "__main__":
    main()
