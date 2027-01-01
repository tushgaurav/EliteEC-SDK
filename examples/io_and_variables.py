"""Read the IO and system variables, then test writing B, I and D variables.

Reading works in any mode. Writing needs Remote mode: the script writes a
test value, reads it back, and puts the old value back.

Pass --output N to also switch digital output N on for one second. Only do
that if nothing dangerous is wired to it.
"""

import argparse
import sys
import time

from robot import EliteError, Robot, RobotMode


def io_and_variables(robot_ip: str, addr: int, output=None) -> None:
    robot = Robot(robot_ip)
    connected, message = robot.connect()
    print(message)
    if not connected:
        sys.exit(1)

    try:
        # -- reading ------------------------------------------------------
        print("Digital inputs 0-19: ", [robot.get_input(i) for i in range(20)])
        print("Digital outputs 0-19:", [robot.get_output(i) for i in range(20)])
        print("Analog inputs 0-2:   ", [robot.get_analog_input(i) for i in range(3)])

        print(f"B{addr}:", robot.get_sys_var_b(addr))
        print(f"I{addr}:", robot.get_sys_var_i(addr))
        print(f"D{addr}:", robot.get_sys_var_d(addr))
        if robot.get_sys_var_p_state(addr):
            print(f"P{addr}:", robot.get_sys_var_p(addr))
        else:
            print(f"P{addr}: not set")

        # -- writing ------------------------------------------------------
        if robot.get_robot_mode() != RobotMode.REMOTE:
            print("Not in Remote mode, so skipping the writes.")
            return

        old = robot.get_sys_var_b(addr)
        robot.set_sys_var_b(addr, 123)
        print(f"B{addr}: wrote 123, read back {robot.get_sys_var_b(addr)}")
        robot.set_sys_var_b(addr, old)

        old = robot.get_sys_var_i(addr)
        robot.set_sys_var_i(addr, -123)
        print(f"I{addr}: wrote -123, read back {robot.get_sys_var_i(addr)}")
        robot.set_sys_var_i(addr, old)

        old = robot.get_sys_var_d(addr)
        robot.set_sys_var_d(addr, 1.5)
        print(f"D{addr}: wrote 1.5, read back {robot.get_sys_var_d(addr)}")
        robot.set_sys_var_d(addr, old)

        if output is not None:
            old = robot.get_output(output)
            robot.set_output(output, True)
            print(f"Output {output} on:", robot.get_output(output))
            time.sleep(1)
            robot.set_output(output, old)
            print(f"Output {output} back to:", robot.get_output(output))
    except EliteError as exc:
        print("ERROR:", exc)
        sys.exit(2)
    finally:
        robot.disconnect()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--ip", default="192.168.0.2")
    parser.add_argument("--addr", type=int, default=255, help="variable address to use, 0-255")
    parser.add_argument("--output", type=int, help="digital output to switch on for 1 s")
    args = parser.parse_args()
    io_and_variables(args.ip, args.addr, args.output)
