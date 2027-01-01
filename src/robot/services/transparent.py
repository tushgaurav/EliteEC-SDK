"""Transparent transmission service (manual section 2.2.7).

Streams servo target points to the controller's buffer for smooth, externally
generated motion. Typical use::

    robot.move_by_joint(points[0], speed=30, wait=True)
    robot.transparent_transmission_init(lookahead=400, t=10, smoothness=0.1)
    for p in points:
        robot.tt_put_servo_joint_to_buf(p)
    ...
    robot.tt_clear_servo_joint_buf()

All commands are Remote mode only.
"""

from typing import Optional, Sequence

from ._base import ServiceBase, floats, params


class TransparentTransmissionService(ServiceBase):
    _tt_response_enabled = True

    def transparent_transmission_init(
        self, lookahead: int, t: int, smoothness: float, response_enable: Optional[bool] = None
    ) -> bool:
        """Start transparent transmission. ``transparent_transmission_init``

        Args:
            lookahead: Look-ahead time in ms, 10-1000.
            t: Sampling period in ms, 2-100.
            smoothness: Gain, 0-1.
            response_enable: If False, :meth:`tt_put_servo_joint_to_buf` gets
                no reply from the controller, which allows higher rates. The
                SDK remembers this setting and stops waiting for replies.
        """
        result = self.call(
            "transparent_transmission_init",
            params(lookahead=lookahead, t=t, smoothness=float(smoothness), response_enable=response_enable),
        )
        self._tt_response_enabled = response_enable is None or bool(response_enable)
        return result

    def get_transparent_transmission_state(self) -> bool:
        """Return True while transparent transmission is active. ``get_transparent_transmission_state``"""
        return bool(self.call("get_transparent_transmission_state"))

    def tt_put_servo_joint_to_buf(
        self,
        target_pos: Optional[Sequence[float]] = None,
        target_pose: Optional[Sequence[float]] = None,
        response: Optional[bool] = None,
    ):
        """Append one target point to the buffer. ``tt_put_servo_joint_to_buf``

        Pass exactly one of ``target_pos`` (joint angles) or ``target_pose``
        (Cartesian pose).

        Args:
            response: Whether to wait for a reply. Defaults to the
                ``response_enable`` value given to :meth:`transparent_transmission_init`.

        Returns:
            True/False from the controller, or None when no reply is expected.
        """
        if (target_pos is None) == (target_pose is None):
            raise ValueError("Pass exactly one of target_pos or target_pose")
        payload = {"targetPos": floats(target_pos)} if target_pos is not None else {"targetPose": floats(target_pose)}
        if response is None:
            response = self._tt_response_enabled
        if response:
            return self.call("tt_put_servo_joint_to_buf", payload)
        self.send_only("tt_put_servo_joint_to_buf", payload)
        return None

    def tt_clear_servo_joint_buf(self) -> bool:
        """Clear the transparent transmission buffer. ``tt_clear_servo_joint_buf``"""
        return self.call("tt_clear_servo_joint_buf")

    def tt_set_current_servo_joint(self, target_pos: Sequence[float]) -> bool:
        """Set the current servo target joint point. ``tt_set_current_servo_joint``

        Deprecated by the manual; use :meth:`tt_put_servo_joint_to_buf`.
        """
        return self.call("tt_set_current_servo_joint", {"targetPos": floats(target_pos)})
