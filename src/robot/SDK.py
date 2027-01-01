"""Socket client for the Elite Robots EC series control interface (port 8055).

The :class:`Robot` class speaks the JSON-RPC protocol described in the
"EC Series SDK-Socket Script Manual" and exposes every documented command as a
method. Method names are the snake_case form of the manual's JSON-RPC method
names (``getRobotState`` -> :meth:`Robot.get_robot_state`), and each method's
docstring names the JSON-RPC method it sends.

The camelCase methods that earlier versions of this SDK provided
(``getStatus``, ``getVariable``, ``runJbi``, ...) are still available with
their original return values.
"""

import collections
import json
import socket
import threading
import time
from typing import Any, Dict, Optional

from .enums import RobotState, to_enum
from .exceptions import (
    CommandError,
    EliteError,
    MethodNotFoundError,
    RobotConnectionError,
    RobotNotConnectedError,
    RobotTimeoutError,
)
from .services import (
    BackdriveService,
    EthernetIPService,
    ForceControlService,
    ForceSensorService,
    IOService,
    KinematicsService,
    MovementService,
    ParamService,
    ProfinetService,
    SerialPortService,
    ServoService,
    SystemService,
    TCIService,
    TrajectoryService,
    TransparentTransmissionService,
)
from .services.variables import VariableService

_MAX_STALE_IDS = 4096


def _decode_result(result: Any) -> Any:
    """The controller wraps results in a JSON string (``"result": "[1, 2]"``).

    Decode it when possible; plain strings that are not JSON are returned as is.
    """
    if isinstance(result, str):
        try:
            return json.loads(result)
        except ValueError:
            return result
    return result


def _command_error(method: str, error: Any) -> CommandError:
    if isinstance(error, dict):
        code, message = error.get("code"), error.get("message", "")
    else:
        code, message = None, str(error)
    cls = MethodNotFoundError if code == CommandError.METHOD_NOT_FOUND else CommandError
    return cls(method, code, message)


class Robot(
    ServoService,
    ParamService,
    MovementService,
    KinematicsService,
    IOService,
    VariableService,
    TransparentTransmissionService,
    SystemService,
    TrajectoryService,
    ProfinetService,
    BackdriveService,
    EthernetIPService,
    ForceSensorService,
    SerialPortService,
    TCIService,
    ForceControlService,
):
    """A connection to one EC series robot.

    Example::

        from robot import Robot

        with Robot("192.168.1.200") as bot:      # connects, and disconnects on exit
            print(bot.get_robot_state())
            print(bot.get_tcp_pose())

    Commands raise :class:`~robot.exceptions.CommandError` when the controller
    rejects them, and :class:`~robot.exceptions.RobotConnectionError` when the
    connection fails. Commands that the manual documents as returning
    true/false return that value; check it for write and motion commands.

    A ``Robot`` can be shared between threads: requests are serialised.

    Args:
        ip: The controller's IP address.
        port: The control-interface port (8055).
        timeout: Seconds to wait for the connection and for each reply.
    """

    def __init__(self, ip: str, port: int = 8055, timeout: float = 5.0):
        self.ip_address = ip
        self.port = int(port)
        self.timeout = timeout
        self.connect_success = False
        self.sock: Optional[socket.socket] = None
        self._buf = b""
        self._next_id = 0
        self._stale_ids = set()
        self._stale_order = collections.deque()
        self._lock = threading.RLock()

    # ------------------------------------------------------------------
    # Connection
    # ------------------------------------------------------------------

    def connect(self) -> list:
        '''
        This function is used to establish a connection with the robot.

        Returns:
            list: [bool, str] -> [True, "Robot connected at IP (ACTUAL IP)"] or [False, "Cannot connect at IP (ACTUAL IP)"]
        '''
        with self._lock:
            if self.sock is not None:
                self._close()
            try:
                sock = socket.create_connection((self.ip_address, self.port), timeout=self.timeout)
            except OSError as exc:
                return [
                    False,
                    f"Cannot connect at IP:{self.ip_address}:{self.port} ({exc}). "
                    "Check that the robot is powered on and reachable from this system.",
                ]
            sock.settimeout(self.timeout)
            try:
                sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            except OSError:
                pass
            self.sock = sock
            self.connect_success = True
            self._buf = b""
            self._stale_ids.clear()
            self._stale_order.clear()
            # Streaming reply settings are per session on the controller.
            self._tt_response_enabled = True
            self._push_pos_response = True
            self._push_force_response = True
            return [True, f"Robot connected at IP:{self.ip_address}"]

    def disconnect(self) -> list:
        '''
        This function is used to disconnect from the robot.

        Returns:
            list: [bool, str] -> [True, "Robot Disconnect Success"]
        '''
        with self._lock:
            if self.sock is not None:
                self._close()
                return [True, "Robot Disconnect Success"]
            self.connect_success = False
            return [True, "Robot Disconnect Success, Robot was already disconnected."]

    @property
    def is_connected(self) -> bool:
        return self.connect_success and self.sock is not None

    def __enter__(self):
        if not self.is_connected:
            ok, message = self.connect()
            if not ok:
                raise RobotConnectionError(message)
        return self

    def __exit__(self, exc_type, exc, tb):
        self.disconnect()

    def _close(self):
        try:
            self.sock.close()
        except OSError:
            pass
        self.sock = None
        self.connect_success = False
        self._buf = b""

    # ------------------------------------------------------------------
    # JSON-RPC transport
    # ------------------------------------------------------------------

    def call(self, method: str, params: Optional[Dict[str, Any]] = None, timeout: Optional[float] = None) -> Any:
        """Send any JSON-RPC command and return its decoded result.

        Use this for commands that do not have a dedicated method yet.

        Args:
            method: JSON-RPC method name, exactly as in the manual.
            params: Parameters as a dict, or None.
            timeout: Seconds to wait for the reply (defaults to ``self.timeout``).

        Raises:
            RobotNotConnectedError: :meth:`connect` has not succeeded.
            CommandError: The controller returned an error.
            RobotTimeoutError: No reply within the timeout.
            RobotConnectionError: The connection failed.
        """
        response = self._request(method, params, timeout)
        if "error" in response:
            raise _command_error(method, response["error"])
        if "result" not in response:
            raise RobotConnectionError(f"Malformed reply to {method}: {response!r}")
        return _decode_result(response["result"])

    def send_only(self, method: str, params: Optional[Dict[str, Any]] = None) -> None:
        """Send a command without waiting for a reply.

        For the streaming commands whose reply has been switched off
        (``tt_put_servo_joint_to_buf``, ``push_pos``, ``push_external_force``).
        """
        with self._lock:
            self._require_connection()
            request_id = self._new_id()
            self._mark_stale(request_id)  # discard a reply if one arrives anyway
            try:
                self.sock.sendall(self._encode(method, params, request_id))
            except OSError as exc:
                self._close()
                raise RobotConnectionError(f"Connection lost while sending {method}: {exc}") from exc

    def _require_connection(self):
        if not self.is_connected:
            raise RobotNotConnectedError(f"Robot not connected at IP:{self.ip_address}. Call connect() first.")

    def _new_id(self) -> int:
        self._next_id = self._next_id % 2_000_000_000 + 1
        return self._next_id

    @staticmethod
    def _encode(method: str, params: Optional[Dict[str, Any]], request_id: int) -> bytes:
        message = {"jsonrpc": "2.0", "method": method, "params": params if params else [], "id": request_id}
        return (json.dumps(message) + "\n").encode("utf-8")

    def _mark_stale(self, request_id: int):
        self._stale_ids.add(request_id)
        self._stale_order.append(request_id)
        if len(self._stale_order) > _MAX_STALE_IDS:
            self._stale_ids.discard(self._stale_order.popleft())

    def _request(self, method: str, params: Optional[Dict[str, Any]], timeout: Optional[float]) -> dict:
        with self._lock:
            self._require_connection()
            request_id = self._new_id()
            wait = self.timeout if timeout is None else timeout
            try:
                self.sock.sendall(self._encode(method, params, request_id))
                deadline = time.monotonic() + wait
                while True:
                    message = self._read_message(deadline)
                    reply_id = message.get("id") if isinstance(message, dict) else None
                    if reply_id == request_id:
                        return message
                    if reply_id in self._stale_ids:
                        # Late reply to an earlier timed-out or send-only request.
                        self._stale_ids.discard(reply_id)
                        continue
                    if not isinstance(message, dict):
                        raise RobotConnectionError(f"Unexpected reply to {method}: {message!r}")
                    # Requests are serialised by the lock, so any other reply
                    # belongs to this request.
                    return message
            except socket.timeout as exc:
                self._mark_stale(request_id)
                raise RobotTimeoutError(f"No reply to {method} within {wait} s") from exc
            except OSError as exc:
                self._close()
                raise RobotConnectionError(f"Connection lost during {method}: {exc}") from exc
            finally:
                if self.sock is not None:
                    self.sock.settimeout(self.timeout)

    def _read_message(self, deadline: float):
        """Return the next JSON message from the socket.

        Messages end with a newline, and replies can be longer than one
        ``recv`` call returns, so data is buffered until a message is complete.
        """
        while True:
            newline = self._buf.find(b"\n")
            if newline != -1:
                line, self._buf = self._buf[:newline].strip(), self._buf[newline + 1 :]
                if not line:
                    continue
                try:
                    return json.loads(line.decode("utf-8"))
                except ValueError as exc:
                    raise RobotConnectionError(f"Invalid JSON from controller: {line[:200]!r}") from exc
            if self._buf.strip():
                # Tolerate a final message without its trailing newline.
                try:
                    message = json.loads(self._buf.decode("utf-8"))
                except ValueError:
                    pass
                else:
                    self._buf = b""
                    return message
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise socket.timeout()
            self.sock.settimeout(remaining)
            chunk = self.sock.recv(65536)
            if not chunk:
                raise ConnectionResetError("controller closed the connection")
            self._buf += chunk

    # ------------------------------------------------------------------
    # Legacy API (kept for backwards compatibility)
    # ------------------------------------------------------------------

    def sendCMD(self, cmd, params=None, id=1):
        '''
        Note: This function should not be used directly, instead use the execute function.

        Internal Function to send commands to the robot.
        This function is essentially the same as mentioned in the 
        official Programming Manual.
        All commands are mentioned in the Programming Manual.

        Attributes:
            cmd (string): The command that we want to send.
            params (dict): If the commands requires additional parameters, specify here.
            id (int): Ignored. Request ids are now assigned automatically.

        '''
        try:
            response = self._request(cmd, params or None, None)
        except EliteError:
            return (False, None, None)
        if "result" in response:
            return (True, _decode_result(response["result"]), response.get("id"))
        if "error" in response:
            return (False, response["error"], response.get("id"))
        return (False, None, None)

    def execute(self, command: str, params: dict = None) -> list:
        '''
        This function is used to execute commands on the robot. Better version of the official sendCMD function.

        Attributes:
            command (string): The command that we want to execute.
            params (dict): If the commands requires additional parameters, specify here.

        Returns:
            list: [int, str] -> [ID, "Result of the command"]

        Raises:
            RobotNotConnectedError: If the robot is not connected.
        '''
        response = self._request(command, params or None, None)
        if "error" in response:
            raise _command_error(command, response["error"])
        return [response.get("id"), _decode_result(response.get("result"))]

    def getStatus(self) -> str:
        '''
        Get the status of the robot. The status can be one of the following:
        - STOP
        - PAUSE
        - EMERGENCY_STOP
        - RUNNING
        - ALARM
        - COLLISION

        Returns:
            str: The status of the robot.

        '''
        state = to_enum(RobotState, self.call("getRobotState"))
        return state.name if isinstance(state, RobotState) else str(state)

    def getRobotMode(self) -> str:
        '''
        Get the mode of the robot. The mode can be one of the following:
        - TEACHING
        - OPERATING
        - REMOTE

        Returns:
            str: The mode of the robot.

        '''
        modes = ["TEACHING", "OPERATING", "REMOTE"]
        mode = self.call("getRobotMode")
        return modes[mode] if isinstance(mode, int) and 0 <= mode < len(modes) else str(mode)

    def getCollisionStatus(self) -> bool:
        '''
        Get the collision status of the robot.

        Returns:
            bool: True if collision detection is enabled, False otherwise.

        '''
        return self.get_collision_enable_status()

    def setCollisionDetection(self, status: bool) -> bool:
        '''
        Set the collision detection status of the robot.

        Attributes:
            status (bool): True to enable collision detection, False to disable.

        Returns:
            bool: True if collision detection status is set, False otherwise.

        '''
        return self.set_collision_enable(status)

    def getVariable(self, variable_type: str, variable_address: int) -> list:
        '''
        This function is used to get the value of a variable from the robot.

        Attributes:
            variable_type (string): The type of variable we want to get, for example: SysVarI, SysVarB, etc.
            variable_address (int): The address of the variable we want to get.

        Returns:
            list: [int, str] -> [ID, Value of the variable]
        '''
        return self.execute(f"get{variable_type}", {"addr": variable_address})

    def setVariable(self, variable_type: str, variable_address: int, variable_value) -> list:
        '''
        This function is used to set the value of a variable from the robot.

        Attributes:
            variable_type (string): The type of variable we want to set, for example: SysVarI, SysVarB, etc.
            variable_address (int): The address of the variable we want to set.
            variable_value (int): The value of the variable we want to set.

        Returns:
            list: [int, str] -> [ID, Result of the command]
        '''
        return self.execute(f"set{variable_type}", {"addr": variable_address, "value": variable_value})

    def setServoStatus(self, status: int) -> list:
        '''
        This function is used to set the servo status of the robot.

        Attributes:
            status (int): The status of the servo, 0 for OFF and 1 for ON.

        Returns:
            list: [int, str] -> [ID, Result of the command]
        '''
        return self.execute("set_servo_status", {"status": int(status)})

    def stopOperation(self) -> bool:
        '''
        This function is used to stop the robot operation.

        Returns:
            bool: True if the robot is stopped, False otherwise.
        '''
        return self.stop()

    def setSpeed(self, speed) -> bool:
        '''
        This function is used to set the robot running speed.

        Attributes:
            speed (double [0.05,100]): The speed value.

        Returns:
            bool: True if the speed is set, False otherwise.
        '''
        return self.set_speed(speed)

    def checkJbiExist(self, jbi_filename: str) -> bool:
        '''
        This function is used to check if a jbi file exists on the robot.

        Attributes:
            jbi_filename (string): The name of the jbi file we want to check.

        Returns:
            bool: True if the jbi file exists, False otherwise.
        '''
        return self.check_jbi_exist(jbi_filename)

    def runJbi(self, jbi_filename) -> list:
        '''
        This function is used to run a jbi file on the robot.

        Attributes:
            jbi_filename (string): The name of the jbi file we want to run.

        Returns:
            list: [int, str] -> [ID, Result of the command]
        '''
        if not self.check_jbi_exist(jbi_filename):
            raise EliteError(f"Jbi file {jbi_filename} does not exist.")
        return self.execute("runJbi", {"filename": jbi_filename})

    def getJbiState(self) -> list:
        '''
        This function is used to get the state of the jbi file running on the robot.

        Returns:
            list: [int, str] -> [ID, Result of the command]
        '''
        return self.execute("getJbiState")

    def __repr__(self):
        return f"Robot Object at IP:{self.ip_address}, Connection:{self.connect_success}"


if __name__ == "__main__":
    print("This is a library file, not a standalone script.")
