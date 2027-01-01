"""External force sensor (manual 2.2.13) and force control (manual 2.2.16)."""

from typing import Optional, Sequence

from ..enums import ForceDataSource, ForceMode, to_enum
from ._base import ServiceBase, floats, ints, opt_int, params


class ForceSensorService(ServiceBase):
    """Feed readings from your own force/torque sensor to the controller.

    Only works when the force-control data source is set to SDK on the
    pendant (``get_force_ctrl_mode() == ForceDataSource.SDK``).
    """

    _push_force_response = True

    def start_push_force(self, return_flag: bool = True) -> bool:
        """Mark the start of a force-data stream. ``start_push_force``

        Args:
            return_flag: If False, :meth:`push_external_force` gets no reply
                (faster streaming). The SDK remembers this setting.
        """
        result = self.call("start_push_force", {"return_flag": bool(return_flag)})
        self._push_force_response = bool(return_flag)
        return result

    def push_external_force(self, index: int, torque_arry: Sequence[float], response: Optional[bool] = None):
        """Send one force/torque reading. ``push_external_force``

        Args:
            index: Sequence counter, 0-65535; increase it on every call (it is
                wrapped to 0 after 65535).
            torque_arry: ``[fx, fy, fz, tx, ty, tz]`` in the sensor frame;
                force in kg, torque in kg*m.
            response: Whether to wait for a reply; defaults to ``return_flag``.
        """
        payload = {"index": int(index) % 65536, "torque_arry": floats(torque_arry)}
        if response is None:
            response = self._push_force_response
        if response:
            return self.call("push_external_force", payload)
        self.send_only("push_external_force", payload)
        return None

    def stop_push_force(self) -> bool:
        """End the force-data stream. ``stop_push_force``"""
        return self.call("stop_push_force")

    def get_force_ctrl_mode(self) -> ForceDataSource:
        """Return where the force data comes from. ``get_force_ctrl_mode``"""
        return to_enum(ForceDataSource, self.call("get_force_ctrl_mode"))


class ForceControlService(ServiceBase):
    """Force control mode (controller v3.6.2+)."""

    def start_force_mode(
        self,
        mode: Optional[ForceMode] = None,
        arr_frame: Optional[Sequence[float]] = None,
        arr_optional: Optional[Sequence[int]] = None,
        arr_torque: Optional[Sequence[float]] = None,
        arr_speed: Optional[Sequence[float]] = None,
    ) -> bool:
        """Start force control, or update its parameters. ``start_force_mode``

        Args:
            mode: Fixed / point / motion / TCP / pose (default fixed). The
                manual says only fixed and TCP are currently selectable.
            arr_frame: Force-control frame ``[x, y, z, rx, ry, rz]`` (mm, rad);
                default ``[0]*6`` = the TCP frame.
            arr_optional: Per-axis :class:`~robot.enums.ForceAxisMode`
                (default all motion control).
            arr_torque: Target ``[fx, fy, fz, tx, ty, tz]``.
            arr_speed: Speed limits ``[vx, vy, vz, wx, wy, wz]`` in mm/s and deg/s.

        The robot must not be moving. Force control and drag teaching are
        mutually exclusive, and a jog ends force control.
        """
        return self.call(
            "start_force_mode",
            params(
                mode=opt_int(mode),
                arr_frame=None if arr_frame is None else floats(arr_frame),
                arr_optional=None if arr_optional is None else ints(arr_optional),
                arr_torque=None if arr_torque is None else floats(arr_torque),
                arr_speed=None if arr_speed is None else floats(arr_speed),
            ),
        )

    def end_force_mode(self) -> bool:
        """End force control (stops the robot). ``end_force_mode``"""
        return self.call("end_force_mode")

    def get_force_mode_state(self) -> bool:
        """Return True while force control is active. ``get_force_mode_state``"""
        return bool(self.call("get_force_mode_state"))

    def zero_force_sensor(self) -> bool:
        """Zero the force sensor at its current reading. ``zero_force_sensor``

        Remote mode only.
        """
        return self.call("zero_force_sensor")
