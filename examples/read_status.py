"""Print the robot's state, position and analog inputs.

Based on Example 2 in the SDK-Socket manual (section 2.3.2). It only reads,
so it works in any mode.
"""

import argparse
import sys

from robot import EliteError, Robot, UnitType


def name(value):
    """Enum name for printing (RobotState.STOP -> "STOP")."""
    return getattr(value, "name", value)


def read_status(robot_ip: str) -> None:
    robot = Robot(robot_ip)
    connected, message = robot.connect()
    print(message)
    if not connected:
        sys.exit(1)

    try:
        print("Software version:  ", robot.get_soft_version())
        print("Robot mode:        ", name(robot.get_robot_mode()))
        print("Robot state:       ", name(robot.get_robot_state()))
        print("Servos on:         ", robot.get_servo_status())
        print("Encoders synced:   ", robot.get_motor_status())
        print("Collision detected:", robot.get_collision_state())

        # Joint angles in degrees.
        print("Joint positions:   ", robot.get_joint_pos())

        # TCP pose in the base frame: x, y, z in mm, rx, ry, rz in degrees.
        print("TCP pose:          ", robot.get_tcp_pose(unit_type=UnitType.DEGREE))

        for addr in range(3):
            print(f"Analog input {addr}:    ", robot.get_analog_input(addr), "V")
    except EliteError as exc:
        print("ERROR:", exc)
        sys.exit(2)
    finally:
        robot.disconnect()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--ip", default="192.168.0.2")
    args = parser.parse_args()
    read_status(args.ip)
