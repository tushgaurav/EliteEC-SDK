"""Servo service (manual section 2.2.1)."""

import time

from ..enums import RobotState
from ..exceptions import EliteError
from ._base import ServiceBase, params


class ServoService(ServiceBase):
    def get_servo_status(self) -> bool:
        """Return True if the arm servos are enabled. ``getServoStatus``"""
        return bool(self.call("getServoStatus"))

    def set_servo_status(self, enabled: bool) -> bool:
        """Switch the arm servos on or off. ``set_servo_status``

        Remote mode only.
        """
        return self.call("set_servo_status", params(status=bool(enabled)))

    def sync_motor_status(self) -> bool:
        """Synchronise the servo encoder data. ``syncMotorStatus``

        Remote mode only.
        """
        return self.call("syncMotorStatus")

    def clear_alarm(self) -> bool:
        """Clear the current alarm. ``clearAlarm``

        Remote mode only.
        """
        return self.call("clearAlarm")

    def get_motor_status(self) -> bool:
        """Return True if the servo encoders are synchronised. ``getMotorStatus``"""
        return bool(self.call("getMotorStatus"))

    def enable_servo(self, clear_alarm: bool = False, timeout: float = 5.0) -> bool:
        """Run the start-up sequence used throughout the manual's examples.

        1. Optionally clear an active alarm (only if ``clear_alarm`` is True).
        2. Synchronise the encoders if they are not synchronised.
        3. Switch the servos on, then wait until the controller reports them on.

        Remote mode only.

        Args:
            clear_alarm: Clear an active alarm first. Off by default so that
                faults are never silently acknowledged.
            timeout: Seconds to wait for the servos to report "on".

        Returns:
            True once the servos are on.

        Raises:
            EliteError: The servos did not come on within ``timeout``.
        """
        if clear_alarm and self.call("getRobotState") == RobotState.ALARM:
            self.clear_alarm()
            time.sleep(0.5)
        if not self.get_motor_status():
            self.sync_motor_status()
            time.sleep(0.5)
        if self.get_servo_status():
            return True
        self.set_servo_status(True)
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if self.get_servo_status():
                return True
            time.sleep(0.1)
        raise EliteError(f"Servos did not switch on within {timeout} s")
