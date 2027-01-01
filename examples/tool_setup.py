"""Set a tool's payload and tool centre point (TCP).

Based on Example 3 in the SDK-Socket manual (section 2.3.3). The script shows
the tool's current settings and asks before changing anything.

A wrong payload makes collision detection less reliable, so replace the
values below with your tool's real ones before answering yes.

The robot must be in Remote mode.
"""

import argparse
import sys

from robot import EliteError, Robot, RobotMode, UnitType

TOOL_NUMBER = 0

# Payload: mass in kg and centre of gravity [x, y, z] in mm (manual's example values).
PAYLOAD_MASS = 6
PAYLOAD_COG = [20.2, 40, 30.5]

# TCP offset from the flange: x, y, z in mm and rx, ry, rz in degrees
# (here a straight tool 100 mm long).
TCP = [0, 0, 100, 0, 0, 0]


def tool_setup(robot_ip: str) -> None:
    robot = Robot(robot_ip)
    connected, message = robot.connect()
    print(message)
    if not connected:
        sys.exit(1)

    try:
        print(f"Tool {TOOL_NUMBER} now:")
        print("  Payload:", robot.get_tool_payload(TOOL_NUMBER))
        print("  TCP:    ", robot.get_tcp_pos(TOOL_NUMBER, unit_type=UnitType.DEGREE))

        print(f"New values: mass {PAYLOAD_MASS} kg, centre of gravity {PAYLOAD_COG}, TCP {TCP}")
        if input(f"Write these to tool {TOOL_NUMBER}? [y/N] ").strip().lower() != "y":
            print("Nothing changed.")
            return

        if robot.get_robot_mode() != RobotMode.REMOTE:
            print("ERROR: Switch the robot to Remote mode on the teach pendant first.")
            sys.exit(2)

        # The tool used in teach mode. For play and Remote mode it is set_auto_run_tool_number().
        print("Switch to tool:", robot.set_tool_number(TOOL_NUMBER))
        print("Set payload:   ", robot.cmd_set_payload(TOOL_NUMBER, PAYLOAD_MASS, PAYLOAD_COG))
        print("Set TCP:       ", robot.cmd_set_tcp(TOOL_NUMBER, TCP, unit_type=UnitType.DEGREE))

        print(f"Tool {TOOL_NUMBER} after:")
        print("  Payload:", robot.get_tool_payload(TOOL_NUMBER))
        print("  TCP:    ", robot.get_tcp_pos(TOOL_NUMBER, unit_type=UnitType.DEGREE))
    except EliteError as exc:
        print("ERROR:", exc)
        sys.exit(3)
    finally:
        robot.disconnect()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--ip", default="192.168.0.2")
    args = parser.parse_args()
    tool_setup(args.ip)
