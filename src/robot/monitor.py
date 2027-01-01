"""Monitor interface (port 8056, manual chapter 3).

The controller pushes a 1024-byte status packet roughly every 8 ms over a
long-lived TCP connection. :class:`RobotMonitor` reads and decodes those
packets into :class:`MonitorData`.

Packets pile up in the socket buffer if they are read more slowly than they
arrive, so a slow reader using :meth:`RobotMonitor.read` would see
increasingly old data. Use :meth:`RobotMonitor.read_latest` to skip the
backlog and get the newest packet.

Example::

    from robot import RobotMonitor

    with RobotMonitor("192.168.1.200") as mon:
        data = mon.read_latest()
        print(data.robot_state, data.joint_pos, data.tcp_pose)
"""

import datetime
import socket
import struct
from dataclasses import dataclass
from typing import Iterator, List, Optional, Tuple

from .enums import CycleMode, RobotMode, RobotState, to_enum
from .exceptions import RobotConnectionError, RobotNotConnectedError, RobotTimeoutError

PACKET_SIZE = 1024
MATCHING_WORD = 0xEC8056EC

# (field name, struct format, count). Network byte order. The layout follows
# the example in chapter 3.2 of the manual; it adds up to 1024 bytes.
_LAYOUT: List[Tuple[str, str, int]] = [
    ("message_size", "I", 1),
    ("timestamp", "Q", 1),
    ("cycle_mode", "B", 1),
    ("joint_pos", "d", 8),
    ("tcp_pose", "d", 6),
    ("user_pose", "d", 6),
    ("torque", "d", 8),
    ("robot_state", "i", 1),
    ("servo_ready", "i", 1),
    ("can_motor_run", "i", 1),
    ("motor_speed", "i", 8),
    ("robot_mode", "i", 1),
    ("analog_input", "d", 3),
    ("analog_output", "d", 5),
    ("digital_input", "Q", 1),
    ("digital_output", "Q", 1),
    ("collision", "B", 1),
    ("flange_pose", "d", 6),
    ("user_flange_pose", "d", 6),
    ("emergency_stop", "B", 1),
    ("tcp_speed", "d", 1),
    ("joint_speed", "d", 8),
    ("tcp_acc", "d", 1),
    ("joint_acc", "d", 8),
    ("joint_temperature", "d", 6),
    ("joint_torque", "d", 6),
    ("ext_joint_torques", "d", 6),
    ("ext_tcp_force_in_tool", "d", 6),
    ("drag_state", "B", 1),
]
_FORMAT = "!" + "".join(f"{count}{fmt}" for _, fmt, count in _LAYOUT) + "220xI"
_STRUCT = struct.Struct(_FORMAT)
assert _STRUCT.size == PACKET_SIZE, _STRUCT.size
_HEADER = struct.pack("!I", PACKET_SIZE)
_TRAILER = struct.pack("!I", MATCHING_WORD)


@dataclass
class MonitorData:
    """One decoded monitor packet.

    Poses are ``[x, y, z, rx, ry, rz]`` in mm and radians. Joint arrays have
    8 entries (the controller supports up to 8 axes; a 6-axis arm uses the
    first 6). Fields marked with a version are only meaningful on that
    controller version or newer.
    """

    message_size: int
    timestamp: int  #: milliseconds since 1970-01-01 (UTC)
    cycle_mode: CycleMode
    joint_pos: List[float]  #: degrees
    tcp_pose: List[float]  #: base frame
    user_pose: List[float]  #: current user frame
    torque: List[float]  #: per-mille of rated joint torque
    robot_state: RobotState
    servo_ready: bool  #: brakes released
    can_motor_run: bool  #: encoders synchronised
    motor_speed: List[int]  #: rpm
    robot_mode: RobotMode
    analog_input: List[float]  #: volts
    analog_output: List[float]  #: volts
    digital_input: int  #: bit mask, see :meth:`digital_input_bit`
    digital_output: int  #: bit mask, see :meth:`digital_output_bit`
    collision: bool
    flange_pose: List[float]  #: base frame (v2.14.4+)
    user_flange_pose: List[float]  #: user frame (v2.14.4+)
    emergency_stop: bool  #: (v2.16.2+)
    tcp_speed: float  #: mm/s (v2.16.2+)
    joint_speed: List[float]  #: deg/s (v2.16.2+)
    tcp_acc: float  #: mm/s^2
    joint_acc: List[float]  #: deg/s^2
    joint_temperature: List[float]  #: degrees C
    joint_torque: List[float]  #: Nm
    ext_joint_torques: List[float]  #: estimated external joint torque, Nm
    ext_tcp_force_in_tool: List[float]  #: estimated external force/torque in the tool frame, N and Nm
    drag_state: bool  #: drag teaching enabled
    matching_word: int

    @property
    def is_valid(self) -> bool:
        """True if the packet's check word matches (0xEC8056EC)."""
        return self.matching_word == MATCHING_WORD

    @property
    def datetime(self) -> datetime.datetime:
        """The packet timestamp as a timezone-aware UTC datetime."""
        return datetime.datetime.fromtimestamp(self.timestamp / 1000.0, tz=datetime.timezone.utc)

    def digital_input_bit(self, index: int) -> bool:
        """Return digital input ``index`` (0-63)."""
        return bool((self.digital_input >> index) & 1)

    def digital_output_bit(self, index: int) -> bool:
        """Return digital output ``index`` (0-63)."""
        return bool((self.digital_output >> index) & 1)

    @classmethod
    def from_bytes(cls, packet: bytes) -> "MonitorData":
        """Decode one 1024-byte packet."""
        if len(packet) != PACKET_SIZE:
            raise ValueError(f"Monitor packet must be {PACKET_SIZE} bytes, got {len(packet)}")
        values = iter(_STRUCT.unpack(packet))
        fields = {}
        for name, _, count in _LAYOUT:
            fields[name] = next(values) if count == 1 else [next(values) for _ in range(count)]
        fields["matching_word"] = next(values)
        fields["cycle_mode"] = to_enum(CycleMode, fields["cycle_mode"])
        fields["robot_state"] = to_enum(RobotState, fields["robot_state"])
        fields["robot_mode"] = to_enum(RobotMode, fields["robot_mode"])
        for name in ("servo_ready", "can_motor_run", "collision", "emergency_stop", "drag_state"):
            fields[name] = bool(fields[name])
        return cls(**fields)


class RobotMonitor:
    """Reader for the 8056 monitor stream.

    Args:
        ip: The controller's IP address.
        port: The monitor port (8056).
        timeout: Seconds to wait for the connection and for each packet.
    """

    def __init__(self, ip: str, port: int = 8056, timeout: float = 2.0):
        self.ip_address = ip
        self.port = int(port)
        self.timeout = timeout
        self.sock: Optional[socket.socket] = None
        self._buf = bytearray()

    def connect(self) -> None:
        """Open the monitor connection.

        Raises:
            RobotConnectionError: The connection failed.
        """
        self.disconnect()
        try:
            self.sock = socket.create_connection((self.ip_address, self.port), timeout=self.timeout)
        except OSError as exc:
            raise RobotConnectionError(f"Cannot connect to monitor port {self.ip_address}:{self.port} ({exc})") from exc
        self.sock.settimeout(self.timeout)
        self._buf = bytearray()

    def disconnect(self) -> None:
        if self.sock is not None:
            try:
                self.sock.close()
            except OSError:
                pass
        self.sock = None
        self._buf = bytearray()

    @property
    def is_connected(self) -> bool:
        return self.sock is not None

    def __enter__(self):
        if self.sock is None:
            self.connect()
        return self

    def __exit__(self, exc_type, exc, tb):
        self.disconnect()

    def __iter__(self) -> Iterator[MonitorData]:
        """Yield every packet, in order."""
        while True:
            yield self.read()

    def read(self) -> MonitorData:
        """Return the next packet in the stream (may be old if you read slowly)."""
        return MonitorData.from_bytes(self._next_packet())

    def read_latest(self) -> MonitorData:
        """Discard any backlog and return the newest complete packet."""
        self._fill(blocking=False)
        whole = len(self._buf) // PACKET_SIZE
        if whole > 1:
            del self._buf[: (whole - 1) * PACKET_SIZE]
        return MonitorData.from_bytes(self._next_packet())

    def _next_packet(self) -> bytes:
        """Take one packet off the buffer, resynchronising on packet boundaries if needed."""
        scanned = 0
        while True:
            while len(self._buf) < PACKET_SIZE:
                self._fill(blocking=True)
            if self._buf[:4] == _HEADER and self._buf[PACKET_SIZE - 4 : PACKET_SIZE] == _TRAILER:
                packet = bytes(self._buf[:PACKET_SIZE])
                del self._buf[:PACKET_SIZE]
                return packet
            if scanned > 4 * PACKET_SIZE:
                raise RobotConnectionError(
                    "No valid monitor packet found in the stream (expected a 1024-byte packet "
                    "ending in 0xEC8056EC). Is this port 8056 on a v2.13.1+ controller?"
                )
            index = self._buf.find(_HEADER, 1)
            drop = index if index != -1 else max(1, len(self._buf) - 3)
            del self._buf[:drop]
            scanned += drop

    def _fill(self, blocking: bool) -> None:
        if self.sock is None:
            raise RobotNotConnectedError("RobotMonitor is not connected. Call connect() first.")
        try:
            if blocking:
                chunk = self.sock.recv(65536)
                if not chunk:
                    raise ConnectionResetError("controller closed the monitor connection")
                self._buf += chunk
                return
            self.sock.setblocking(False)
            try:
                while True:
                    chunk = self.sock.recv(65536)
                    if not chunk:
                        raise ConnectionResetError("controller closed the monitor connection")
                    self._buf += chunk
            except BlockingIOError:
                pass
            finally:
                self.sock.settimeout(self.timeout)
        except socket.timeout as exc:
            raise RobotTimeoutError(f"No monitor data within {self.timeout} s") from exc
        except OSError as exc:
            self.disconnect()
            raise RobotConnectionError(f"Monitor connection lost: {exc}") from exc
