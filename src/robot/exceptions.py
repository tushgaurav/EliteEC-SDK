"""Exceptions raised by the Elite EC SDK.

All exceptions derive from :class:`EliteError`, which itself derives from
``Exception``, so existing ``except Exception`` handlers keep working.
"""


class EliteError(Exception):
    """Base class for every error raised by this SDK."""


class RobotNotConnectedError(EliteError):
    """A command was issued before :meth:`Robot.connect` succeeded."""


class RobotConnectionError(EliteError):
    """The socket failed, or the robot sent something unreadable."""


class RobotTimeoutError(RobotConnectionError, TimeoutError):
    """The robot did not answer within the timeout.

    The connection stays open; a late reply to the timed-out request is
    discarded automatically.
    """


class CommandError(EliteError):
    """The controller answered a command with a JSON-RPC error object.

    Attributes:
        method: The JSON-RPC method that failed.
        code: The JSON-RPC error code returned by the controller.
        message: The error message returned by the controller.
    """

    # Codes documented in the SDK manual (section 2).
    METHOD_NOT_FOUND = -32601
    INTERNAL_ERROR = -32693

    def __init__(self, method, code, message):
        self.method = method
        self.code = code
        self.message = message
        text = f"{method} failed (code {code}): {message}"
        if code == self.INTERNAL_ERROR:
            text += (
                " -- check that the parameters are within range and that the"
                " robot is in the required mode (most write and motion"
                " commands require Remote mode)."
            )
        super().__init__(text)


class MethodNotFoundError(CommandError):
    """The controller does not know the method (code -32601).

    Usually a typo, or a command that the controller firmware is too old for.
    """


class MotionError(EliteError):
    """A motion ended in an emergency stop, alarm or collision state."""

    def __init__(self, state):
        self.state = state
        super().__init__(f"Motion ended with robot state {state!r}")
