"""Backdrive service (manual section 2.2.11)."""

from ._base import ServiceBase


class BackdriveService(ServiceBase):
    def get_servo_brake_off_status(self):
        """Return the per-joint brake-release state. ``get_servo_brake_off_status``

        Only available in backdrive mode.
        """
        return self.call("get_servo_brake_off_status")

    def get_backdrive_status(self) -> bool:
        """Return True while in backdrive mode. ``get_backdrive_status``"""
        return bool(self.call("get_backdrive_status"))

    def enter_backdrive(self) -> bool:
        """Enter backdrive mode. ``enter_backdrive``

        Remote mode only; the robot must be in the reset state.
        """
        return self.call("enter_backdrive")

    def exit_backdrive(self) -> bool:
        """Leave backdrive mode. ``exit_backdrive``

        Remote mode only.
        """
        return self.call("exit_backdrive")

    def reset_robot_status(self) -> bool:
        """Reset the controller state. ``reset_robot_status``

        Remote mode only. The robot must be stopped or in an error state
        (other than an emergency-stop alarm).
        """
        return self.call("reset_robot_status")
