"""Print the controller's recent log lines.

Uses the log port (8058) by default, or the raw log port (8059) with --raw.
Works in any mode.
"""

import argparse
import sys

from robot import EliteError, read_logs, read_raw_logs


def print_logs(robot_ip: str, log_type: str, lines, raw: bool) -> None:
    try:
        if raw:
            print(read_raw_logs(robot_ip, lines=lines))
        else:
            print(read_logs(robot_ip, log_type=log_type, lines=lines))
    except (EliteError, OSError) as exc:
        print("ERROR:", exc)
        sys.exit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--ip", default="192.168.0.2")
    parser.add_argument(
        "--type",
        default="Error",
        choices=["Error", "Warning", "Info"],
        help="Error: errors only; Warning: errors and warnings; Info: everything",
    )
    parser.add_argument("--lines", default="20", help='number of recent lines, or "all"')
    parser.add_argument("--raw", action="store_true", help="read the raw log instead")
    args = parser.parse_args()

    lines = args.lines if args.lines == "all" else int(args.lines)
    print_logs(args.ip, args.type, lines, args.raw)
