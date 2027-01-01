"""Move the robot: a joint move, a straight line up, then back to the start.

Every move is relative to where the robot is now, and the script asks before
moving. Keep the emergency stop within reach.

The robot must be in Remote mode.
"""

import argparse
import sys

from robot import EliteError, MotionError, Robot, RobotMode

JOINT_SPEED = 10  # percent of the maximum joint speed
LINE_SPEED = 50  # mm/s
BASE_TURN = 20  # degrees to turn joint 1
LIFT = 50  # mm to move the TCP up


def move_robot(robot_ip: str) -> None:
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
        print("Start joints:", start)
        print(f"The robot will turn joint 1 by {BASE_TURN} degrees, move {LIFT} mm up, then return.")
        if input("Move now? [y/N] ").strip().lower() != "y":
            return

        robot.enable_servo()

        # 1. Joint move. wait=True blocks until the robot stops.
        target = list(start)
        target[0] += BASE_TURN
        print("Joint move:", robot.move_by_joint(target, speed=JOINT_SPEED, wait=True))

        # 2. Straight line up. moveByLine takes joint angles, so convert the
        #    Cartesian target with inverse kinematics first.
        pose = robot.get_tcp_pose()
        pose[2] += LIFT
        joints = robot.inverse_kinematic(pose, reference_pos=robot.get_joint_pos())
        print("Line move:", robot.move_by_line(joints, speed=LINE_SPEED, wait=True))

        # 3. Back to where we started.
        print("Return:", robot.move_by_joint(start, speed=JOINT_SPEED, wait=True))
        print("End joints:", robot.get_joint_pos())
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
    move_robot(args.ip)
