"""Clear the alarm, synchronise the encoders and switch the servos on.

Based on Example 1 in the SDK-Socket manual (section 2.3.1), one step at a
time. ``robot.enable_servo(clear_alarm=True)`` does the same in one call.

The robot must be in Remote mode.
"""

import argparse
import sys
import time

from robot import EliteError, Robot, RobotMode


def servo_on(robot_ip: str) -> None:
    robot = Robot(robot_ip)
    connected, message = robot.connect()
    print(message)
    if not connected:
        sys.exit(1)

    try:
        if robot.get_robot_mode() != RobotMode.REMOTE:
            print("ERROR: Switch the robot to Remote mode on the teach pendant first.")
            sys.exit(2)

        print("Clear alarm:", robot.clear_alarm())
        time.sleep(1)

        if robot.get_motor_status():
            print("Encoders already synchronised.")
        else:
            print("Synchronise encoders:", robot.sync_motor_status())
            time.sleep(0.5)

        print("Turn on the servos:", robot.set_servo_status(True))
        time.sleep(1)

        print("Servos on:", robot.get_servo_status())
    except EliteError as exc:
        print("ERROR:", exc)
        sys.exit(3)
    finally:
        robot.disconnect()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--ip", default="192.168.0.2")
    args = parser.parse_args()
    servo_on(args.ip)
