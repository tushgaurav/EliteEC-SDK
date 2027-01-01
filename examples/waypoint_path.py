"""Run a path of several waypoints that blend into one smooth motion.

The waypoints turn joint 1 left and right of where the robot is now, then
return. The blend radius lets the robot pass near a waypoint without
stopping at it.

The robot must be in Remote mode.
"""

import argparse
import sys

from robot import EliteError, MotionError, MoveType, Robot, RobotMode

SPEED = 20  # percent of the maximum joint speed
BLEND_RADIUS = 50  # mm; the last waypoint must have 0


def waypoint_path(robot_ip: str) -> None:
    robot = Robot(robot_ip)
    connected, message = robot.connect()
    print(message)
    if not connected:
        sys.exit(1)

    try:
        if robot.get_robot_mode() != RobotMode.REMOTE:
            print("ERROR: Switch the robot to Remote mode on the teach pendant first.")
            sys.exit(2)

        start = robot.get_joint_pos()
        waypoints = []
        for turn in (15, -15, 0):
            point = list(start)
            point[0] += turn
            waypoints.append(point)

        print("Waypoints:")
        for point in waypoints:
            print("  ", point)
        if input("Run this path? [y/N] ").strip().lower() != "y":
            return

        robot.enable_servo()

        robot.clear_path_point()
        for i, point in enumerate(waypoints):
            last = i == len(waypoints) - 1
            # Use MoveType.LINE for a straight-line segment to the point.
            robot.add_path_point(
                point,
                MoveType.JOINT,
                speed=SPEED,
                circular_radius=0 if last else BLEND_RADIUS,
            )

        count = robot.move_by_path(wait=True)
        print("Waypoints run:", count)
    except MotionError as exc:
        print("Motion stopped:", exc)
        sys.exit(3)
    except KeyboardInterrupt:
        robot.stop()
        print("Stopped.")
    except EliteError as exc:
        print("ERROR:", exc)
        sys.exit(4)
    finally:
        robot.disconnect()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--ip", default="192.168.0.2")
    args = parser.parse_args()
    waypoint_path(args.ip)
