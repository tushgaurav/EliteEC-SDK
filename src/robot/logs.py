"""Log interface (port 8058, manual chapter 4) and raw log interface (port 8059, chapter 5).

Example::

    from robot import read_logs, read_raw_logs

    print(read_logs("192.168.1.200", log_type="Warning", lines=50))
    print(read_raw_logs("192.168.1.200", lines=10))
"""

import socket
from typing import Union

from .exceptions import RobotConnectionError

LOG_PORT = 8058
RAW_LOG_PORT = 8059
LOG_TYPES = ("Error", "Warning", "Info")


def _query(ip: str, port: int, commands, idle_timeout: float) -> str:
    try:
        sock = socket.create_connection((ip, port), timeout=idle_timeout)
    except OSError as exc:
        raise RobotConnectionError(f"Cannot connect to log port {ip}:{port} ({exc})") from exc
    chunks = []
    try:
        sock.settimeout(idle_timeout)
        for command in commands:
            sock.sendall(f"{command}\n".encode("utf-8"))
        # The controller does not mark the end of the output; stop once it
        # has been quiet for idle_timeout seconds.
        while True:
            try:
                data = sock.recv(65536)
            except socket.timeout:
                break
            if not data:
                break
            chunks.append(data)
        try:
            sock.sendall(b"exit\n")
        except OSError:
            pass
    finally:
        sock.close()
    return b"".join(chunks).decode("utf-8", errors="replace")


def read_logs(
    ip: str,
    log_type: str = "Info",
    lines: Union[int, str] = "all",
    port: int = LOG_PORT,
    idle_timeout: float = 2.0,
) -> str:
    """Return controller log entries.

    Args:
        ip: The controller's IP address.
        log_type: ``"Error"`` (errors only), ``"Warning"`` (errors and
            warnings) or ``"Info"`` (everything).
        lines: ``"all"`` or the number of most recent lines.
        port: The log port (8058).
        idle_timeout: Stop reading after this many seconds without data.
    """
    if log_type not in LOG_TYPES:
        raise ValueError(f"log_type must be one of {LOG_TYPES}, got {log_type!r}")
    return _query(ip, port, [f"Type={log_type}", _lines(lines)], idle_timeout)


def read_raw_logs(
    ip: str,
    lines: Union[int, str] = 10,
    port: int = RAW_LOG_PORT,
    idle_timeout: float = 2.0,
) -> str:
    """Return raw controller log entries (controller v2.14.0+).

    Args:
        lines: ``"all"`` or the number of most recent lines.
    """
    return _query(ip, port, [_lines(lines)], idle_timeout)


def _lines(lines: Union[int, str]) -> str:
    if lines == "all":
        return "all"
    count = int(lines)
    if count < 1:
        raise ValueError("lines must be 'all' or a positive integer")
    return str(count)
