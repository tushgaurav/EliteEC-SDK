"""Python SDK for Elite Robots EC series cobots.

* :class:`Robot` -- the control interface (port 8055): every command in the
  EC SDK-Socket manual v3.8.2.
* :class:`RobotMonitor` -- the real-time status stream (port 8056).
* :func:`read_logs` / :func:`read_raw_logs` -- the log interfaces (ports 8058/8059).
"""

__version__ = "0.1.0"

from . import enums, exceptions
from .enums import (
    CondType,
    CoordinateSystem,
    CycleMode,
    FlangeButton,
    FlangeButtonState,
    ForceAxisMode,
    ForceDataSource,
    ForceMode,
    JbiRunState,
    MoveType,
    RobotMode,
    RobotState,
    RobotType,
    SerialDevice,
    SpeedType,
    TrajectoryCheck,
    UnitType,
)
from .exceptions import (
    CommandError,
    EliteError,
    MethodNotFoundError,
    MotionError,
    RobotConnectionError,
    RobotNotConnectedError,
    RobotTimeoutError,
)
from .Logo import Logo
from .logs import read_logs, read_raw_logs
from .monitor import MonitorData, RobotMonitor
from .SDK import Robot
from .services import JbiStatus

DOWNLOADS = "https://www.eliterobots.com/downloads/"

__all__ = [
    "Robot",
    "RobotMonitor",
    "MonitorData",
    "JbiStatus",
    "read_logs",
    "read_raw_logs",
    "Logo",
    "DOWNLOADS",
    # enums
    "CondType",
    "CoordinateSystem",
    "CycleMode",
    "FlangeButton",
    "FlangeButtonState",
    "ForceAxisMode",
    "ForceDataSource",
    "ForceMode",
    "JbiRunState",
    "MoveType",
    "RobotMode",
    "RobotState",
    "RobotType",
    "SerialDevice",
    "SpeedType",
    "TrajectoryCheck",
    "UnitType",
    # exceptions
    "CommandError",
    "EliteError",
    "MethodNotFoundError",
    "MotionError",
    "RobotConnectionError",
    "RobotNotConnectedError",
    "RobotTimeoutError",
]
