"""Parameter service (manual section 2.2.2).

Most getters work in any mode; setters are marked "Remote mode only" where the
manual says so. Poses are ``[x, y, z, rx, ry, rz]`` with x/y/z in mm and the
rotation unit selected by ``unit_type`` (radians when omitted).
"""

from typing import List, Optional, Sequence

from ..enums import (
    CoordinateSystem,
    CycleMode,
    FlangeButton,
    FlangeButtonState,
    RobotMode,
    RobotState,
    RobotType,
    UnitType,
    to_enum,
)
from ._base import ServiceBase, floats, opt_int, params


class ParamService(ServiceBase):
    # -- state and mode ----------------------------------------------------

    def get_robot_state(self) -> RobotState:
        """Return the robot state. ``getRobotState``

        The emergency-stop state is only reported briefly before it turns into
        an alarm; use :meth:`get_estop_status` to check the e-stop reliably.
        """
        return to_enum(RobotState, self.call("getRobotState"))

    def get_robot_mode(self) -> RobotMode:
        """Return the robot mode (teach / play / remote). ``getRobotMode``"""
        return to_enum(RobotMode, self.call("getRobotMode"))

    def get_robot_type(self):
        """Return the robot type, e.g. ``RobotType.SIX_AXIS_COLLABORATIVE``. ``getRobotType``"""
        return to_enum(RobotType, self.call("getRobotType"))

    def get_robot_subtype(self) -> int:
        """Return the robot subtype. ``getRobotSubtype`` (v2.16.2+)"""
        return self.call("getRobotSubtype")

    def get_estop_status(self) -> bool:
        """Return True while the emergency stop is active. ``get_estop_status``"""
        return bool(self.call("get_estop_status"))

    def get_alarm_num(self):
        """Return the numbers of the last 5 alarms, or False on failure. ``getAlarmNum``"""
        return self.call("getAlarmNum")

    def get_servo_alarm_state(self) -> bool:
        """Return True if the servo is in an alarm state. ``get_servo_alarm_state``"""
        return bool(self.call("get_servo_alarm_state"))

    def get_servo_precise_position_status(self) -> bool:
        """Return True if the servo encoder position is precise. ``get_servo_precise_position_status``"""
        return bool(self.call("get_servo_precise_position_status"))

    # -- joint / pose readback -------------------------------------------

    def get_joint_pos(self) -> List[float]:
        """Return the joint positions at the output side, in degrees. ``get_joint_pos``"""
        return self.call("get_joint_pos")

    def get_motor_pos(self) -> List[float]:
        """Return the joint positions at the motor (input) side. ``get_motor_pos``"""
        return self.call("get_motor_pos")

    def get_tcp_pose(
        self,
        coordinate_num: Optional[int] = None,
        tool_num: Optional[int] = None,
        unit_type: Optional[UnitType] = None,
    ) -> List[float]:
        """Return the TCP pose. ``get_tcp_pose``

        Args:
            coordinate_num: -1 for the base frame, 0-7 for a user frame. The
                controller ignores it unless ``tool_num`` is also sent, so
                ``tool_num`` defaults to -1 (current tool) when only this is given.
            tool_num: -1 for the current tool, 0-7 for a specific tool.
            unit_type: Unit of rx/ry/rz in the result (radians when omitted).
        """
        if coordinate_num is not None and tool_num is None:
            tool_num = -1
        return self.call(
            "get_tcp_pose",
            params(coordinate_num=coordinate_num, tool_num=tool_num, unit_type=opt_int(unit_type)),
        )

    def get_tcp_pose_in_user(self, unit_type: Optional[UnitType] = None) -> List[float]:
        """Return the TCP pose in the current user frame. ``getTcpPoseInUser``"""
        return self.call("getTcpPoseInUser", params(unit_type=opt_int(unit_type)))

    def get_base_flange_pose(self, unit_type: Optional[UnitType] = None) -> List[float]:
        """Return the flange-centre pose in the base frame. ``get_base_flange_pose`` (v2.14.4+)"""
        return self.call("get_base_flange_pose", params(unit_type=opt_int(unit_type)))

    def get_user_flange_pose(self, unit_type: Optional[UnitType] = None) -> List[float]:
        """Return the flange-centre pose in the user frame. ``get_user_flange_pose`` (v2.14.4+)"""
        return self.call("get_user_flange_pose", params(unit_type=opt_int(unit_type)))

    def get_actual_tcp(self, tool_num: Optional[int] = None, user_num: Optional[int] = None) -> List[float]:
        """Return the actual TCP pose. ``get_actual_tcp``

        Args:
            tool_num: Tool 0-7; the current tool when omitted.
            user_num: User frame 0-7; the base frame when omitted.
        """
        return self.call("get_actual_tcp", params(tool_num=tool_num, user_num=user_num))

    def get_target_tcp(self, tool_num: Optional[int] = None, user_num: Optional[int] = None) -> List[float]:
        """Return the target (interpolated) TCP pose. ``get_target_tcp``"""
        return self.call("get_target_tcp", params(tool_num=tool_num, user_num=user_num))

    def get_actual_joint(self) -> List[float]:
        """Return the actual joint positions. ``get_actual_joint``"""
        return self.call("get_actual_joint")

    def get_target_joint(self) -> List[float]:
        """Return the target (interpolated) joint positions. ``get_target_joint``"""
        return self.call("get_target_joint")

    def get_interp_pose(self, pose1: Sequence[float], pose2: Sequence[float], ratio: float) -> List[float]:
        """Linearly interpolate between two poses (rx/ry/rz in radians). ``get_interp_pose``

        Args:
            ratio: 0.0 returns ``pose1``, 1.0 returns ``pose2``.
        """
        return self.call("get_interp_pose", {"data1": floats(pose1), "data2": floats(pose2), "ratio": float(ratio)})

    def get_current_encode(self) -> List[float]:
        """Return the current encoder values. ``getCurrentEncode``"""
        return self.call("getCurrentEncode")

    # -- speed / acceleration / torque / temperature ----------------------

    def get_motor_speed(self) -> List[float]:
        """Return the motor speeds. ``get_motor_speed``"""
        return self.call("get_motor_speed")

    def get_joint_speed(self) -> List[float]:
        """Return the joint speeds in deg/s. ``get_joint_speed``"""
        return self.call("get_joint_speed")

    def get_joint_acc(self) -> List[float]:
        """Return the joint accelerations in deg/s^2. ``get_joint_acc``"""
        return self.call("get_joint_acc")

    def get_tcp_speed(self) -> float:
        """Return the TCP speed in mm/s. ``get_tcp_speed``"""
        return self.call("get_tcp_speed")

    def get_tcp_acc(self) -> float:
        """Return the TCP acceleration in mm/s^2. ``get_tcp_acc``"""
        return self.call("get_tcp_acc")

    def get_motor_torque(self) -> List[float]:
        """Return the joint torques in per-mille of rated torque. ``get_motor_torque``"""
        return self.call("get_motor_torque")

    def get_joint_torques(self) -> List[float]:
        """Return the "external" joint torques (motor torque minus self-drive torque). ``get_joint_torques``"""
        return self.call("get_joint_torques")

    def get_tcp_force(self, ref_tcp: Optional[int] = None) -> List[float]:
        """Return the external force/torque at the TCP. ``get_tcp_force``

        Args:
            ref_tcp: 0 = base frame, 1 = TCP frame (default).

        Returns:
            ``[fx, fy, fz, tx, ty, tz]``.
        """
        return self.call("get_tcp_force", params(ref_tcp=ref_tcp))

    def get_joint_temp(self) -> List[float]:
        """Return the joint temperatures. ``get_joint_temp``"""
        return self.call("get_joint_temp")

    def get_speed(self) -> float:
        """Return the automatic-run speed percentage. ``getSpeed``"""
        return self.call("getSpeed")

    # -- coordinate systems, tools, user frames ---------------------------

    def get_current_coord(self) -> CoordinateSystem:
        """Return the active jog coordinate system. ``getCurrentCoord``"""
        return to_enum(CoordinateSystem, self.call("getCurrentCoord"))

    def set_current_coord(self, coord_mode: CoordinateSystem) -> bool:
        """Select the active coordinate system. ``setCurrentCoord``

        Remote mode only.
        """
        return self.call("setCurrentCoord", params(coord_mode=int(coord_mode)))

    def get_tool_number(self) -> int:
        """Return the current tool number in teach mode. ``getToolNumber``"""
        return self.call("getToolNumber")

    def set_tool_number(self, tool_num: int) -> bool:
        """Switch the teach-mode tool number (0-7). ``setToolNumber``

        Only affects teach mode, but the command must be sent in Remote mode.
        """
        return self.call("setToolNumber", params(tool_num=tool_num))

    def get_auto_run_tool_number(self) -> int:
        """Return the tool number used in play/remote mode. ``getAutoRunToolNumber`` (v2.14.4+)"""
        return self.call("getAutoRunToolNumber")

    def set_auto_run_tool_number(self, tool_num: int) -> bool:
        """Set the tool number used in play/remote mode. ``setAutoRunToolNumber`` (v2.14.4+)

        Remote mode only.
        """
        return self.call("setAutoRunToolNumber", params(tool_num=tool_num))

    def get_user_number(self) -> int:
        """Return the current user-frame number. ``getUserNumber``"""
        return self.call("getUserNumber")

    def set_user_number(self, user_num: int) -> bool:
        """Switch the current user-frame number (0-7). ``setUserNumber``

        Remote mode only.
        """
        return self.call("setUserNumber", params(user_num=user_num))

    def get_user_frame(self, user_num: int, unit_type: Optional[UnitType] = None) -> List[float]:
        """Return the definition of user frame ``user_num``. ``getUserFrame``"""
        return self.call("getUserFrame", params(user_num=user_num, unit_type=opt_int(unit_type)))

    def set_user_frame(self, user_num: int, user_frame: Sequence[float], unit_type: Optional[UnitType] = None) -> bool:
        """Define user frame ``user_num``. ``setUserFrame``

        Remote mode only.
        """
        return self.call(
            "setUserFrame",
            params(user_num=user_num, user_frame=floats(user_frame), unit_type=opt_int(unit_type)),
        )

    def get_tcp_pos(self, tool_num: int, unit_type: Optional[UnitType] = None) -> List[float]:
        """Return the TCP offset of tool ``tool_num`` (the tool frame data). ``getTcpPos``"""
        return self.call("getTcpPos", params(tool_num=tool_num, unit_type=opt_int(unit_type)))

    def cmd_set_tcp(self, tool_num: int, point: Sequence[float], unit_type: Optional[UnitType] = None) -> bool:
        """Set the TCP offset of tool ``tool_num``. ``cmd_set_tcp``

        Args:
            point: ``[x, y, z, rx, ry, rz]``; x/y/z in mm within [-500, 500].

        Remote mode only.
        """
        return self.call("cmd_set_tcp", params(tool_num=tool_num, point=floats(point), unit_type=opt_int(unit_type)))

    def cmd_set_payload(self, tool_num: int, m: float, cog: Sequence[float]) -> bool:
        """Set the payload mass (kg) and centre of gravity (mm) of a tool. ``cmd_set_payload``

        Remote mode only.
        """
        return self.call("cmd_set_payload", {"tool_num": int(tool_num), "m": float(m), "cog": floats(cog)})

    def get_tool_payload(self, tool_num: int):
        """Return the payload of tool ``tool_num``. ``get_tool_payload``

        Returns:
            The controller's answer, documented as ``m`` (mass, kg) and
            ``tool_cog`` (centre of gravity, ``[x, y, z]``).
        """
        return self.call("get_tool_payload", params(tool_num=tool_num))

    def get_payload(self, tool_num: int) -> float:
        """Return the payload mass of a tool. ``getPayload``

        Deprecated by the manual; use :meth:`get_tool_payload`.
        """
        return self.call("getPayload", params(tool_num=tool_num))

    def get_centre_mass(self, tool_num: int) -> List[float]:
        """Return the payload centre of gravity of a tool. ``getCentreMass``

        Deprecated by the manual; use :meth:`get_tool_payload`.
        """
        return self.call("getCentreMass", params(tool_num=tool_num))

    def get_dh(self, index: int) -> float:
        """Return DH link parameter ``d{index+1}`` (index 0-11). ``getDH``"""
        return self.call("getDH", params(index=index))

    # -- cycle / program --------------------------------------------------

    def get_cycle_mode(self) -> CycleMode:
        """Return the program cycle mode. ``getCycleMode``"""
        return to_enum(CycleMode, self.call("getCycleMode"))

    def set_cycle_mode(self, cycle_mode: CycleMode) -> bool:
        """Set the program cycle mode. ``setCycleMode``

        Remote mode only.
        """
        return self.call("setCycleMode", params(cycle_mode=int(cycle_mode)))

    def get_current_job_line(self) -> int:
        """Return the line number of the JBI program that is running. ``getCurrentJobLine``"""
        return self.call("getCurrentJobLine")

    def get_path_point_index(self) -> int:
        """Return the index of the waypoint being executed, or -1. ``getPathPointIndex``"""
        return self.call("getPathPointIndex")

    def book_program_clear(self) -> bool:
        """Clear the booking (reservation) queue. ``book_program_clear``"""
        return self.call("book_program_clear")

    # -- drag teaching and flange buttons ---------------------------------

    def drag_teach_switch(self, enabled: bool) -> bool:
        """Turn hand-guiding (drag teaching) on or off. ``drag_teach_switch``

        Remote mode only.
        """
        return self.call("drag_teach_switch", {"switch": int(bool(enabled))})

    def get_drag_state(self) -> bool:
        """Return True if drag teaching is enabled. ``get_drag_state``"""
        return bool(self.call("get_drag_state"))

    def set_flange_button(self, button_num: FlangeButton, state: FlangeButtonState) -> bool:
        """Configure a flange (end) button. ``setFlangeButton`` (v2.16.2+)

        Remote mode only.
        """
        return self.call("setFlangeButton", params(button_num=int(button_num), state=int(state)))

    def check_flange_button(self, button_num: FlangeButton):
        """Return how a flange button is configured. ``checkFlangeButton`` (v2.16.2+)"""
        return to_enum(FlangeButtonState, self.call("checkFlangeButton", params(button_num=int(button_num))))

    # -- collision --------------------------------------------------------

    def get_collision_state(self) -> bool:
        """Return True if a collision has been detected. ``getCollisionState``"""
        return bool(self.call("getCollisionState"))

    def reset_collision_state(self) -> bool:
        """Clear the collision state. ``resetCollisionState``

        Remote mode only.
        """
        return self.call("resetCollisionState")

    def get_collision_enable_status(self) -> bool:
        """Return True if collision detection is enabled. ``get_collision_enable_status``"""
        return bool(self.call("get_collision_enable_status"))

    def get_collision_sensitivity(self) -> int:
        """Return the collision sensitivity (%). ``getCollisionSensitivity``"""
        return self.call("getCollisionSensitivity")

    def set_collision_enable(self, enabled: bool) -> bool:
        """Turn collision detection on or off. ``setCollisionEnable``

        The manual marks this command deprecated in favour of the
        ``collision_enable`` argument of :meth:`set_safety_params`.
        """
        return self.call("setCollisionEnable", {"enable": int(bool(enabled))})

    def set_collision_sensitivity(self, value: int) -> bool:
        """Set the collision sensitivity (10-100 %). ``setCollisionSensitivity``

        Remote mode only. Deprecated by the manual in favour of the
        ``collision_sensitivity`` argument of :meth:`set_safety_params`.
        """
        return self.call("setCollisionSensitivity", params(value=value))

    # -- safety parameters ------------------------------------------------

    def get_remote_sys_password(self) -> str:
        """Return the controller-generated string used to derive the safety password. ``get_remote_sys_password``"""
        return self.call("get_remote_sys_password")

    def set_safety_params(
        self,
        password: str,
        enable: bool,
        mode: int,
        power: float,
        momentum: float,
        tool_force: float,
        elbow_force: float,
        speed: float,
        collision_enable: Optional[bool] = None,
        collision_sensitivity: Optional[int] = None,
    ) -> bool:
        """Set the safety limits. ``setSafetyParams``

        Args:
            password: ``"123456"`` if no Remote-mode password has been set on
                the pendant. Otherwise the MD5 of the string returned by
                :meth:`get_remote_sys_password` combined with the Remote-mode
                password (see manual 2.2.2.33).
            enable: Enable the safety limits.
            mode: 0 = normal mode, 1 = reduced mode.
            power: 80-1500 W.
            momentum: 5-90 kg*m/s.
            tool_force: 100-400 N.
            elbow_force: 100-400 N.
            speed: Speed percentage, 0-100.
            collision_enable: Optionally switch collision detection.
            collision_sensitivity: Optionally set collision sensitivity (10-100 %).

        Supported in Remote and Play mode.
        """
        return self.call(
            "setSafetyParams",
            params(
                password=password,
                enable=bool(enable),
                mode=int(mode),
                power=float(power),
                momentum=float(momentum),
                tool_force=float(tool_force),
                elbow_force=float(elbow_force),
                speed=float(speed),
                collision_enable=collision_enable,
                collision_sensitivity=collision_sensitivity,
            ),
        )

    def get_robot_safety_params_enabled(self) -> bool:
        """Return True if the safety limits are enabled. ``getRobotSafetyParamsEnabled`` (v2.16.2+)"""
        return bool(self.call("getRobotSafetyParamsEnabled"))

    def get_robot_safety_power(self):
        """Return the power limit in normal and reduced mode. ``getRobotSafetyPower`` (v2.16.2+)"""
        return self.call("getRobotSafetyPower")

    def get_robot_safety_momentum(self):
        """Return the momentum limit in normal and reduced mode. ``getRobotSafetyMomentum`` (v2.16.2+)"""
        return self.call("getRobotSafetyMomentum")

    def get_robot_safety_tool_force(self):
        """Return the tool-force limit in normal and reduced mode. ``getRobotSafetyToolForce`` (v2.16.2+)"""
        return self.call("getRobotSafetyToolForce")

    def get_robot_safety_elbow_force(self):
        """Return the elbow-force limit in normal and reduced mode. ``getRobotSafetyElbowForce`` (v2.16.2+)"""
        return self.call("getRobotSafetyElbowForce")

    def get_robot_speed_percentage(self):
        """Return the speed-percentage limit in normal and reduced mode. ``getRobotSpeedPercentage`` (v2.16.2+)"""
        return self.call("getRobotSpeedPercentage")

    def get_robot_drag_startup_max_speed(self) -> float:
        """Return the maximum start-up speed while dragging. ``getRobotDragStartupMaxSpeed`` (v2.16.2+)"""
        return self.call("getRobotDragStartupMaxSpeed")

    def get_robot_torque_error_max_percents(self) -> float:
        """Return the maximum torque-error percentage. ``getRobotTorqueErrorMaxPercents`` (v2.16.2+)"""
        return self.call("getRobotTorqueErrorMaxPercents")
