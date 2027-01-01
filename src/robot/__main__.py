"""Interactive connection test: ``python -m robot`` or the ``test-connection`` command."""

import json
from enum import Enum

from .exceptions import EliteError
from .Logo import Logo
from .SDK import Robot


def main():
    print(Logo.ASCII_ART)
    print(Logo.STRING_LOGO)

    ip_addr = input("Enter the IP address of the robot (DEFAULT 192.168.0.2): ").strip() or "192.168.0.2"
    port_text = input("Enter the port of the robot (DEFAULT 8055): ").strip()
    try:
        port = int(port_text) if port_text else 8055
    except ValueError:
        print(f"Invalid port {port_text!r}")
        return

    print(f"Connecting to {ip_addr}:{port}...")
    robot = Robot(ip_addr, port)
    connected, message = robot.connect()
    print(message)
    if not connected:
        return

    try:
        for label, getter in (
            ("Robot state", robot.get_robot_state),
            ("Robot mode", robot.get_robot_mode),
            ("Servo enabled", robot.get_servo_status),
            ("Collision detection enabled", robot.get_collision_enable_status),
            ("Controller version", robot.get_soft_version),
            ("Joint positions", robot.get_joint_pos),
            ("TCP pose", robot.get_tcp_pose),
        ):
            try:
                value = getter()
                print(f"{label}: {value.name if isinstance(value, Enum) else value}")
            except EliteError as exc:
                print(f"{label}: {exc}")

        print()
        print("Send raw commands from the manual. Parameters are JSON, e.g. {\"addr\": 0}.")
        print("Type 'exit' to quit.")
        while True:
            command = input("Command: ").strip()
            if command in ("exit", "quit"):
                break
            if not command:
                continue
            params_text = input("Parameters (blank for none): ").strip()
            try:
                params = json.loads(params_text) if params_text else None
            except ValueError as exc:
                print(f"Invalid JSON: {exc}")
                continue
            try:
                print(robot.call(command, params))
            except EliteError as exc:
                print(exc)
    except (KeyboardInterrupt, EOFError):
        print()
    finally:
        print("Disconnecting from the robot...")
        robot.disconnect()


if __name__ == "__main__":
    main()
