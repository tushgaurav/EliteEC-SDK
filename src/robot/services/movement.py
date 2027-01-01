"""Movement service (manual section 2.2.3).

All motion commands are Remote mode only, and the robot must be stopped
before a new motion command is sent (send :meth:`stop` and wait first).

Every motion accepts an optional stop condition. When the condition is met
the unfinished motion is abandoned and the next instruction runs:

* ``cond_type=CondType.DIGITAL_INPUT`` / ``DIGITAL_OUTPUT`` with
  ``cond_num`` (IO address 0-63) and ``cond_value`` (0 or 1), or
* ``cond_type=CondType.CUSTOM`` with ``cond_judgment`` (a JBI ``UNTIL``-style
  expression string).

Every motion also accepts ``wait=True``, which blocks until the robot has
finished moving (see :meth:`MovementService.wait_until_stopped`).
"""

import time
from typing import NamedTuple, Optional, Sequence

from ..enums import CondType, JbiRunState, MoveType, RobotState, SpeedType, UnitType, to_enum
from ..exceptions import EliteError, MotionError
from ._base import ServiceBase, cond_params, floats, opt_int, params

_FAULT_STATES = (RobotState.EMERGENCY_STOP, RobotState.ALARM, RobotState.COLLISION)
_MOVING_STATES = (RobotState.RUNNING, RobotState.PAUSE)


class JbiStatus(NamedTuple):
    """Result of :meth:`MovementService.get_jbi_state`."""

    name: str
    state: JbiRunState


class MovementService(ServiceBase):
    # -- waiting ----------------------------------------------------------

    def wait_until_stopped(self, timeout: Optional[float] = None, poll_interval: float = 0.05) -> RobotState:
        """Block while the robot is running or paused.

        Args:
            timeout: Give up after this many seconds (None waits forever).
            poll_interval: Seconds between ``getRobotState`` polls.

        Returns:
            The first state that is neither RUNNING nor PAUSE.

        Raises:
            TimeoutError: The robot was still moving after ``timeout`` seconds.
        """
        deadline = None if timeout is None else time.monotonic() + timeout
        while True:
            state = to_enum(RobotState, self.call("getRobotState"))
            if state not in _MOVING_STATES:
                return state
            if deadline is not None and time.monotonic() >= deadline:
                raise TimeoutError(f"Robot still {state.name} after {timeout} s")
            time.sleep(poll_interval)

    def _finish_motion(self, result, wait: bool, timeout: Optional[float], start_timeout: float = 0.5):
        """Shared ``wait=True`` handling for the motion commands.

        A freshly accepted motion can take a moment to show up as RUNNING, so
        first wait up to ``start_timeout`` seconds for it to start, then wait
        for it to end.
        """
        if not wait or result is False or result == -1:
            return result
        deadline = time.monotonic() + start_timeout
        while time.monotonic() < deadline:
            state = to_enum(RobotState, self.call("getRobotState"))
            if state in _MOVING_STATES or state in _FAULT_STATES:
                break
            time.sleep(0.01)
        state = self.wait_until_stopped(timeout=timeout)
        if state in _FAULT_STATES:
            raise MotionError(state)
        return result

    # -- point-to-point motions -------------------------------------------

    def move_by_joint(
        self,
        target_pos: Sequence[float],
        speed: float,
        acc: Optional[int] = None,
        dec: Optional[int] = None,
        cond_type: Optional[CondType] = None,
        cond_num: Optional[int] = None,
        cond_value: Optional[int] = None,
        cond_judgment: Optional[str] = None,
        wait: bool = False,
        timeout: Optional[float] = None,
    ) -> bool:
        """Joint motion to ``target_pos`` (joint angles in degrees). ``moveByJoint``

        Args:
            speed: Joint speed percentage, 0.01-100.
            acc: Acceleration percentage 1-100 (controller default 80).
            dec: Deceleration percentage 1-100 (controller default = acc).
            wait: Block until the motion finishes.
            timeout: Seconds to wait when ``wait`` is True.
        """
        result = self.call(
            "moveByJoint",
            {
                "targetPos": floats(target_pos),
                "speed": float(speed),
                **params(acc=acc, dec=dec),
                **cond_params(cond_type, cond_num, cond_value, cond_judgment),
            },
        )
        return self._finish_motion(result, wait, timeout)

    def move_by_line(
        self,
        target_pos: Sequence[float],
        speed: float,
        speed_type: Optional[SpeedType] = None,
        acc: Optional[int] = None,
        dec: Optional[int] = None,
        cond_type: Optional[CondType] = None,
        cond_num: Optional[int] = None,
        cond_value: Optional[int] = None,
        cond_judgment: Optional[str] = None,
        wait: bool = False,
        timeout: Optional[float] = None,
    ) -> bool:
        """Linear motion to ``target_pos``. ``moveByLine``

        Note that the target is given as **joint angles** (degrees), as in the
        manual. Use :meth:`inverse_kinematic` to convert a Cartesian pose, or
        :meth:`move_by_line_coord` to move to a pose directly.

        Args:
            speed: Meaning depends on ``speed_type``; with no ``speed_type`` it
                is the absolute linear speed (mm/s).
            speed_type: See :class:`~robot.enums.SpeedType`.
        """
        result = self.call(
            "moveByLine",
            {
                "targetPos": floats(target_pos),
                "speed": float(speed),
                **params(speed_type=opt_int(speed_type), acc=acc, dec=dec),
                **cond_params(cond_type, cond_num, cond_value, cond_judgment),
            },
        )
        return self._finish_motion(result, wait, timeout)

    def move_by_arc(
        self,
        mid_pos: Sequence[float],
        target_pos: Sequence[float],
        speed: float,
        speed_type: Optional[SpeedType] = None,
        acc: Optional[int] = None,
        dec: Optional[int] = None,
        cond_type: Optional[CondType] = None,
        cond_num: Optional[int] = None,
        cond_value: Optional[int] = None,
        cond_judgment: Optional[str] = None,
        wait: bool = False,
        timeout: Optional[float] = None,
    ) -> bool:
        """Circular motion through ``mid_pos`` to ``target_pos`` (joint angles). ``moveByArc``"""
        result = self.call(
            "moveByArc",
            {
                "midPos": floats(mid_pos),
                "targetPos": floats(target_pos),
                "speed": float(speed),
                **params(speed_type=opt_int(speed_type), acc=acc, dec=dec),
                **cond_params(cond_type, cond_num, cond_value, cond_judgment),
            },
        )
        return self._finish_motion(result, wait, timeout)

    def move_by_rotate(
        self,
        target_pos: Sequence[float],
        speed: float,
        speed_type: Optional[SpeedType] = None,
        acc: Optional[int] = None,
        dec: Optional[int] = None,
        cond_type: Optional[CondType] = None,
        cond_num: Optional[int] = None,
        cond_value: Optional[int] = None,
        wait: bool = False,
        timeout: Optional[float] = None,
    ) -> bool:
        """Rotation about the tool tip to ``target_pos`` (joint angles). ``moveByRotate``

        Deprecated by the manual; kept for older controllers.
        """
        result = self.call(
            "moveByRotate",
            {
                "targetPos": floats(target_pos),
                "speed": float(speed),
                **params(speed_type=opt_int(speed_type), acc=acc, dec=dec),
                **cond_params(cond_type, cond_num, cond_value),
            },
        )
        return self._finish_motion(result, wait, timeout)

    def move_by_line_coord(
        self,
        target_user_pose: Sequence[float],
        speed: float,
        user_coord: Optional[Sequence[float]] = None,
        speed_type: Optional[SpeedType] = None,
        acc: Optional[int] = None,
        dec: Optional[int] = None,
        unit_type: Optional[UnitType] = None,
        cond_type: Optional[CondType] = None,
        cond_num: Optional[int] = None,
        cond_value: Optional[int] = None,
        cond_judgment: Optional[str] = None,
        wait: bool = False,
        timeout: Optional[float] = None,
    ) -> bool:
        """Linear motion to a Cartesian pose in a given frame. ``moveByLineCoord`` (v2.16.2+)

        Args:
            target_user_pose: ``[x, y, z, rx, ry, rz]`` in the frame ``user_coord``.
            user_coord: Frame definition ``[x, y, z, rx, ry, rz]``; the current
                user frame when omitted. ``[0]*6`` means the base frame.
            unit_type: Unit of rx/ry/rz for both poses (radians when omitted).
        """
        result = self.call(
            "moveByLineCoord",
            {
                "targetUserPose": floats(target_user_pose),
                "speed": float(speed),
                **params(
                    user_coord=None if user_coord is None else floats(user_coord),
                    speed_type=opt_int(speed_type),
                    acc=acc,
                    dec=dec,
                    unit_type=opt_int(unit_type),
                ),
                **cond_params(cond_type, cond_num, cond_value, cond_judgment),
            },
        )
        return self._finish_motion(result, wait, timeout)

    # -- waypoint paths ---------------------------------------------------

    def add_path_point(
        self,
        way_point: Sequence[float],
        move_type: MoveType,
        speed: float,
        speed_type: Optional[SpeedType] = None,
        acc: Optional[int] = None,
        dec: Optional[int] = None,
        circular_radius: Optional[float] = None,
        smooth: Optional[int] = None,
        cond_type: Optional[CondType] = None,
        cond_num: Optional[int] = None,
        cond_value: Optional[int] = None,
        cond_judgment: Optional[str] = None,
    ) -> bool:
        """Append a waypoint (joint angles) to the path buffer. ``addPathPoint``

        Args:
            move_type: Joint, line, rotate or arc motion to this point.
            speed: Joint motions: 1-100 %. Others: depends on ``speed_type``.
            speed_type: Ignored for joint motions.
            circular_radius: Blend radius in mm (0-2608). Must be 0 on the last point.
            smooth: Deprecated smoothing level 0-7; prefer ``circular_radius``.

        Remote mode only.
        """
        return self.call(
            "addPathPoint",
            {
                "wayPoint": floats(way_point),
                "moveType": int(move_type),
                "speed": float(speed),
                **params(
                    speed_type=opt_int(speed_type),
                    acc=acc,
                    dec=dec,
                    circular_radius=circular_radius,
                    smooth=smooth,
                ),
                **cond_params(cond_type, cond_num, cond_value, cond_judgment),
            },
        )

    def clear_path_point(self) -> bool:
        """Clear the path buffer. ``clearPathPoint``

        Remote mode only.
        """
        return self.call("clearPathPoint")

    def move_by_path(self, wait: bool = False, timeout: Optional[float] = None) -> int:
        """Run the buffered path. ``moveByPath``

        Returns:
            The number of waypoints, or -1 on failure.

        Remote mode only; the robot must be stopped first.
        """
        return self._finish_motion(self.call("moveByPath"), wait, timeout)

    # -- jogging and constant-speed motion --------------------------------

    def jog(self, index: int, speed: Optional[float] = None) -> bool:
        """Jog one axis/direction. ``jog``

        Args:
            index: Axis or Cartesian direction number, 0-11 (pairs of -/+ for
                each axis in the coordinate system set by :meth:`set_current_coord`).
            speed: Manual speed percentage, 0.05-100.

        The controller stops the jog if it receives no new ``jog`` command for
        1 second, so resend it periodically. Send :meth:`stop` to stop at once.

        Remote mode only.
        """
        return self.call("jog", params(index=index, speed=speed))

    def move_by_speed_j(self, vj: Sequence[float], acc: float, t: float) -> bool:
        """Constant-speed joint motion. ``moveBySpeedj`` (v2.16.2+)

        Args:
            vj: Joint speeds, deg/s.
            acc: Joint acceleration, deg/s^2.
            t: Duration in seconds.

        Remote mode only.
        """
        return self.call("moveBySpeedj", {"vj": floats(vj), "acc": acc, "t": float(t)})

    def stop_j(self, acc: float) -> bool:
        """Stop a :meth:`move_by_speed_j` motion with deceleration ``acc`` (deg/s^2). ``stopj``"""
        return self.call("stopj", {"acc": acc})

    def move_by_speed_l(self, v: Sequence[float], acc: float, t: float, arot: Optional[float] = None) -> bool:
        """Constant-speed Cartesian motion. ``moveBySpeedl`` (v2.16.2+)

        Args:
            v: ``[vx, vy, vz, wx, wy, wz]`` in mm/s and deg/s.
            acc: Linear acceleration, mm/s^2.
            t: Duration in seconds.
            arot: Rotational acceleration, deg/s^2.

        Remote mode only.
        """
        return self.call("moveBySpeedl", {"v": floats(v), "acc": acc, "t": float(t), **params(arot=arot)})

    def stop_l(self, acc: float, arot: Optional[float] = None) -> bool:
        """Stop a :meth:`move_by_speed_l` motion. ``stopl``"""
        return self.call("stopl", {"acc": acc, **params(arot=arot)})

    # -- run control ------------------------------------------------------

    def stop(self) -> bool:
        """Stop the robot. ``stop``

        Remote mode only.
        """
        return self.call("stop")

    def pause(self) -> bool:
        '''
        This function is used to pause the robot operation.

        Returns:
            bool: True if the robot is paused, False otherwise.
        '''
        return self.call("pause")

    def run(self) -> bool:
        '''
        This function is used to run the robot operation.

        Returns:
            bool: True if the robot is running, False otherwise.
        '''
        return self.call("run")

    def set_speed(self, value: float) -> bool:
        """Set the global speed percentage (0.05-100). ``setSpeed`` (v2.13.1+)

        Remote mode only.
        """
        return self.call("setSpeed", {"value": float(value)})

    def calibrate_encoder_zero_position(self) -> bool:
        """Calibrate the encoder zero position. ``calibrate_encoder_zero_position``

        Remote mode only.
        """
        return self.call("calibrate_encoder_zero_position")

    # -- JBI programs -----------------------------------------------------

    def check_jbi_exist(self, filename: str) -> bool:
        """Return True if the JBI program exists on the controller. ``checkJbiExist``"""
        return self.call("checkJbiExist", {"filename": filename}) == 1

    def run_jbi(self, filename: str) -> bool:
        """Run a JBI program. ``runJbi``

        Remote mode only; the robot must be stopped first.
        """
        return self.call("runJbi", {"filename": filename})

    def get_jbi_state(self) -> JbiStatus:
        """Return the name and run state of the current JBI program. ``getJbiState``"""
        result = self.call("getJbiState")
        if not isinstance(result, dict):
            raise EliteError(f"Unexpected getJbiState result: {result!r}")
        return JbiStatus(result.get("jbiName", ""), to_enum(JbiRunState, result.get("runState")))

    def wait_for_jbi(
        self, timeout: Optional[float] = None, poll_interval: float = 0.1, start_timeout: float = 0.5
    ) -> JbiStatus:
        """Block while the current JBI program is running.

        Args:
            timeout: Give up after this many seconds (None waits forever).
            poll_interval: Seconds between ``getJbiState`` polls.
            start_timeout: A program started with :meth:`run_jbi` can take a
                moment to report RUNNING; wait up to this long for it to start.

        Returns:
            The final :class:`JbiStatus`.

        Raises:
            TimeoutError: The program was still running after ``timeout`` seconds.
        """
        start_deadline = time.monotonic() + start_timeout
        status = self.get_jbi_state()
        while status.state != JbiRunState.RUNNING and time.monotonic() < start_deadline:
            time.sleep(0.02)
            status = self.get_jbi_state()

        deadline = None if timeout is None else time.monotonic() + timeout
        while True:
            if status.state != JbiRunState.RUNNING:
                return status
            if deadline is not None and time.monotonic() >= deadline:
                raise TimeoutError(f"JBI program {status.name!r} still running after {timeout} s")
            time.sleep(poll_interval)
            status = self.get_jbi_state()
