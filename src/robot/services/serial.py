"""Controller serial port (manual 2.2.14) and tool (TCI) serial port (manual 2.2.15).

All commands are Remote mode only and need controller v3.6.2+. After opening,
the port defaults to 9600 baud, 8 data bits, no parity, 1 stop bit.

``recv_*`` and ``send_*`` return the controller's reply, documented as an
object with ``result`` (bool), ``size`` (byte count) and, for receive,
``buf`` (the data).
"""

from typing import Optional

from ..enums import SerialDevice
from ._base import ServiceBase, params


def _setopt(baud_rate, bits, event, stop):
    return params(baud_rate=baud_rate, bits=bits, event=event, stop=stop)


def _recv(count, hex, timeout):
    return params(count=int(count), hex=hex, timeout=timeout)


def _send(send_buf, hex):
    return params(send_buf=send_buf, hex=hex)


def _call_timeout(timeout_ms):
    """Socket timeout that outlasts the controller-side receive timeout."""
    return None if timeout_ms is None else 5.0 + timeout_ms / 1000.0


class SerialPortService(ServiceBase):
    def open_serial_port(self, device_type: SerialDevice) -> bool:
        """Open the controller's RS232 (0) or RS485 (1) port. ``open_serial_port``"""
        return self.call("open_serial_port", {"device_type": int(device_type)})

    def setopt_serial_port(
        self,
        baud_rate: Optional[int] = None,
        bits: Optional[int] = None,
        event: Optional[str] = None,
        stop: Optional[int] = None,
    ) -> bool:
        """Configure the open port. ``setopt_serial_port``

        Args:
            baud_rate: 2400 ... 500000 for RS232; up to 3000000 for RS485.
            bits: 7 or 8.
            event: Parity, ``"N"``, ``"O"`` or ``"E"``.
            stop: 1 or 2.
        """
        return self.call("setopt_serial_port", _setopt(baud_rate, bits, event, stop))

    def recv_serial_port(self, count: int, hex: Optional[bool] = None, timeout: Optional[int] = None):
        """Read up to ``count`` (0-256) bytes. ``recv_serial_port``

        Args:
            hex: True for hexadecimal mode, False for text (default).
            timeout: Controller-side timeout in ms (default 100).
        """
        return self.call("recv_serial_port", _recv(count, hex, timeout), timeout=_call_timeout(timeout))

    def send_serial_port(self, send_buf: str, hex: Optional[bool] = None):
        """Send up to 256 characters. ``send_serial_port``"""
        return self.call("send_serial_port", _send(send_buf, hex))

    def flush_serial_port(self) -> bool:
        """``flush_serial_port``"""
        return self.call("flush_serial_port")

    def close_serial_port(self) -> bool:
        """``close_serial_port``"""
        return self.call("close_serial_port")


class TCIService(ServiceBase):
    def open_tci(self) -> bool:
        """Open the tool-flange serial port. ``open_tci``"""
        return self.call("open_tci")

    def setopt_tci(
        self,
        baud_rate: Optional[int] = None,
        bits: Optional[int] = None,
        event: Optional[str] = None,
        stop: Optional[int] = None,
    ) -> bool:
        """Configure the TCI port (baud 2400 ... 2000000, 8 data bits). ``setopt_tci``"""
        return self.call("setopt_tci", _setopt(baud_rate, bits, event, stop))

    def recv_tci(self, count: int, hex: Optional[bool] = None, timeout: Optional[int] = None):
        """Read up to ``count`` (0-256) bytes. ``recv_tci``"""
        return self.call("recv_tci", _recv(count, hex, timeout), timeout=_call_timeout(timeout))

    def send_tci(self, send_buf: str, hex: Optional[bool] = None):
        """Send up to 256 characters. ``send_tci``"""
        return self.call("send_tci", _send(send_buf, hex))

    def flush_tci(self) -> bool:
        """``flush_tci``"""
        return self.call("flush_tci")

    def close_tci(self) -> bool:
        """``close_tci``"""
        return self.call("close_tci")
