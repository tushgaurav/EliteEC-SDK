"""Show live robot data from the monitor port (8056).

The controller sends a status packet about every 8 ms. This prints the newest
one five times a second until Ctrl+C. It only reads, so it works in any mode,
and it can run while another script controls the robot.
"""

import argparse
import sys
import time

from robot import EliteError, RobotMonitor


def name(value):
    """Enum name for printing (RobotState.STOP -> "STOP")."""
    return getattr(value, "name", value)


def monitor(robot_ip: str) -> None:
    try:
        with RobotMonitor(robot_ip) as mon:
            while True:
                data = mon.read_latest()
                joints = ", ".join(f"{j:7.2f}" for j in data.joint_pos[:6])
                print(
                    f"{data.datetime.astimezone():%H:%M:%S}  {name(data.robot_state):<14}"
                    f"joints [{joints}]  TCP z {data.tcp_pose[2]:7.1f} mm  "
                    f"speed {data.tcp_speed:6.1f} mm/s  input 0: {int(data.digital_input_bit(0))}"
                )
                time.sleep(0.2)
    except KeyboardInterrupt:
        pass
    except (EliteError, OSError) as exc:
        print("ERROR:", exc)
        sys.exit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--ip", default="192.168.0.2")
    args = parser.parse_args()
    monitor(args.ip)
