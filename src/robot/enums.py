"""Integer constants used by the controller, as ``IntEnum`` classes.

Every enum member compares equal to its integer value, so code such as
``robot.get_robot_state() == 0`` keeps working, and any method that accepts
one of these enums also accepts the plain integer.
"""

from enum import IntEnum


class RobotState(IntEnum):
    """Returned by ``getRobotState`` (manual 2.2.2.1)."""

    STOP = 0
    PAUSE = 1
    EMERGENCY_STOP = 2
    RUNNING = 3
    ALARM = 4
    COLLISION = 5


class RobotMode(IntEnum):
    """Returned by ``getRobotMode`` (manual 2.2.2.2)."""

    TEACH = 0
    PLAY = 1
    REMOTE = 2


class CoordinateSystem(IntEnum):
    """Used by ``getCurrentCoord`` / ``setCurrentCoord``."""

    JOINT = 0
    BASE = 1
    TOOL = 2
    USER = 3
    CYLINDER = 4


class CycleMode(IntEnum):
    """Used by ``getCycleMode`` / ``setCycleMode``."""

    SINGLE_STEP = 0
    SINGLE_CYCLE = 1
    CONTINUOUS = 2


class JbiRunState(IntEnum):
    """The ``runState`` field returned by ``getJbiState``."""

    STOP = 0
    PAUSE = 1
    EMERGENCY_STOP = 2
    RUNNING = 3
    ERROR = 4


class UnitType(IntEnum):
    """Unit of the rx, ry, rz components of a pose."""

    DEGREE = 0
    RADIAN = 1


class SpeedType(IntEnum):
    """Meaning of ``speed`` in linear, arc and path motions."""

    V = 0  #: linear speed, mm/s
    VR = 1  #: rotational angular speed, deg/s
    AV = 2  #: absolute linear speed
    AVR = 3  #: absolute rotational angular speed


class MoveType(IntEnum):
    """Motion type of a waypoint added with ``addPathPoint``."""

    JOINT = 0
    LINE = 1
    ROTATE = 2
    ARC = 3


class CondType(IntEnum):
    """What the optional stop condition of a motion command watches."""

    DIGITAL_INPUT = 0
    DIGITAL_OUTPUT = 1
    CUSTOM = 2  #: user-defined expression passed in ``cond_judgment``


class FlangeButton(IntEnum):
    BLUE = 0
    GREEN = 1


class FlangeButtonState(IntEnum):
    DISABLED = 0
    DRAG = 1
    MARK = 2


class SerialDevice(IntEnum):
    RS232 = 0
    RS485 = 1


class ForceDataSource(IntEnum):
    """Returned by ``get_force_ctrl_mode``."""

    INTERNAL = 0
    INTERNAL_1 = 1
    SDK = 2
    LUA = 3
    TERMINAL = 4


class ForceMode(IntEnum):
    """``mode`` argument of ``start_force_mode``."""

    FIXED = 0
    POINT = 1
    MOTION = 2
    TCP = 3
    POSE = 4


class ForceAxisMode(IntEnum):
    """Per-axis entries of ``arr_optional`` in ``start_force_mode``."""

    MOTION = 0
    FORCE_TRACKING = 1
    FIXED = 2
    FLOATING = 3
    SPRING = 4
    FLOATING_AND_MOTION = 5
    SPRING_AND_MOTION = 6


class TrajectoryCheck(IntEnum):
    """Returned by ``check_trajectory``."""

    OK = 0
    LENGTH_MISMATCH = -1
    FORMAT_ERROR = -2
    TIMESTAMP_ERROR = -3


class RobotType(IntEnum):
    """Returned by ``getRobotType``."""

    DELTA = 30
    PALLETIZING = 40
    FOUR_AXIS_ROTARY = 41
    SCARA = 43
    VERTICAL_MULTI_JOINT = 60
    SIX_AXIS_COLLABORATIVE = 62


def to_enum(enum_cls, value):
    """Convert ``value`` to ``enum_cls`` when possible, otherwise return it unchanged."""
    try:
        return enum_cls(value)
    except (ValueError, TypeError):
        return value
