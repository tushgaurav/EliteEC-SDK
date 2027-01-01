"""Bring the robot up and start a JBI program.

Port of the original ``Init.py``: switch the servos on, run a JBI program,
then reset system B variable 0 (used by the program as a QR-code flag).

The robot must be in Remote mode.
"""

import argparse
import sys

from robot import EliteError, Robot


def init_system(robot_ip: str = "192.168.0.2", test_mode: bool = False) -> None:
    jbi_filename = "trial" if test_mode else "cashify"

    robot = Robot(robot_ip)
    connected, message = robot.connect()
    print(message)
    if not connected:
        print("ERROR: Can't connect to robot. Exiting...")
        sys.exit(100)

    try:
        robot.enable_servo()
        print("Servo on:", robot.get_servo_status())

        if not robot.check_jbi_exist(jbi_filename):
            print(f"ERROR: JBI program {jbi_filename!r} not found on the controller.")
            sys.exit(101)

        print("JBI run status:", robot.run_jbi(jbi_filename))

        print("System B variable 0:", robot.get_sys_var_b(0))
        print("System B variable 0 set to 0:", robot.set_sys_var_b(0, 0))
    except EliteError as exc:
        print("ERROR:", exc)
        sys.exit(102)
    finally:
        robot.disconnect()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--ip", default="192.168.0.2")
    parser.add_argument("--test", action="store_true", help="run the 'trial' program instead")
    args = parser.parse_args()
    init_system(args.ip, args.test)
