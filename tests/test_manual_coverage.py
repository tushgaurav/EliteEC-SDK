"""Every JSON-RPC method in the EC SDK-Socket manual v3.8.2 must be reachable.

Each method must be called by the SDK and handled by a Robot method that a
user can find. This catches commands that are missing or misspelled.
"""

import inspect
import unittest

import _support  # noqa: F401  (adds src/ to sys.path)
from _support import FakeController

from robot import Robot

MANUAL_METHODS = [
    "addPathPoint", "book_program_clear", "calibrate_encoder_zero_position", "check_trajectory",
    "checkFlangeButton", "checkJbiExist", "clearAlarm", "clearPathPoint", "close_serial_port",
    "close_tci", "cmd_set_payload", "cmd_set_tcp", "convertPoseFromCartToUser",
    "convertPoseFromUserToCart", "drag_teach_switch", "end_force_mode", "enter_backdrive",
    "exit_backdrive", "flush_serial_port", "flush_tci", "flush_trajectory", "get_actual_joint",
    "get_actual_tcp", "get_analog_output", "get_backdrive_status", "get_base_flange_pose",
    "get_collision_enable_status", "get_drag_state", "get_eip_float_input_registers",
    "get_eip_float_output_registers", "get_eip_int_input_registers", "get_eip_int_output_registers",
    "get_estop_status", "get_force_ctrl_mode", "get_force_mode_state", "get_interp_pose",
    "get_joint_acc", "get_joint_pos", "get_joint_speed", "get_joint_temp", "get_joint_torques",
    "get_motor_pos", "get_motor_speed", "get_motor_torque", "get_profinet_float_input_registers",
    "get_profinet_float_output_registers", "get_profinet_int_input_registers",
    "get_profinet_int_output_registers", "get_remote_sys_password", "get_servo_alarm_state",
    "get_servo_brake_off_status", "get_servo_precise_position_status", "get_target_joint",
    "get_target_tcp", "get_tcp_acc", "get_tcp_force", "get_tcp_pose", "get_tcp_speed",
    "get_tool_payload", "get_transparent_transmission_state", "get_user_flange_pose", "getAlarmNum",
    "getAnalogInput", "getAutoRunToolNumber", "getCentreMass", "getCollisionSensitivity",
    "getCollisionState", "getCurrentCoord", "getCurrentEncode", "getCurrentJobLine", "getCycleMode",
    "getDH", "getInput", "getJbiState", "getJointVersion", "getMotorStatus", "getOutput",
    "getPathPointIndex", "getPayload", "getRegisters", "getRobotDragStartupMaxSpeed",
    "getRobotMode", "getRobotSafetyElbowForce", "getRobotSafetyMomentum",
    "getRobotSafetyParamsEnabled", "getRobotSafetyPower", "getRobotSafetyToolForce",
    "getRobotSpeedPercentage", "getRobotState", "getRobotSubtype", "getRobotTorqueErrorMaxPercents",
    "getRobotType", "getServoStatus", "getSoftVersion", "getSpeed", "getSysVarB", "getSysVarD",
    "getSysVarI", "getSysVarP", "getSysVarPState", "getSysVarV", "getTcpPos", "getTcpPoseInUser",
    "getToolNumber", "getUserFrame", "getUserNumber", "getVirtualInput", "getVirtualOutput",
    "inverseKinematic", "jog", "moveByArc", "moveByJoint", "moveByLine", "moveByLineCoord",
    "moveByPath", "moveByRotate", "moveBySpeedj", "moveBySpeedl", "open_serial_port", "open_tci",
    "pause", "pause_trajectory", "poseInv", "poseMul", "positiveKinematic", "push_external_force",
    "push_pos", "recv_serial_port", "recv_tci", "reset_robot_status", "resetCollisionState",
    "resume_trajectory", "run", "runJbi", "save_var_data", "send_serial_port", "send_tci",
    "set_eip_float_output_registers", "set_eip_int_output_registers",
    "set_profinet_float_output_registers", "set_profinet_int_output_registers", "set_servo_status",
    "setAnalogOutput", "setAutoRunToolNumber", "setCollisionEnable", "setCollisionSensitivity",
    "setCurrentCoord", "setCycleMode", "setFlangeButton", "setopt_serial_port", "setopt_tci",
    "setOutput", "setSafetyParams", "setSpeed", "setSysVarB", "setSysVarD", "setSysVarI",
    "setSysVarP", "setSysVarV", "setToolNumber", "setUserFrame", "setUserNumber",
    "setVirtualOutput", "start_force_mode", "start_push_force", "start_push_pos",
    "start_trajectory", "stop", "stop_push_force", "stop_push_pos", "stop_trajectory", "stopj",
    "stopl", "syncMotorStatus", "transparent_transmission_init", "tt_clear_servo_joint_buf",
    "tt_put_servo_joint_to_buf", "tt_set_current_servo_joint", "zero_force_sensor",
]


# Methods from the original SDK whose docstrings are kept as written, so they
# don't name their JSON-RPC method: wrapper name -> method it must send.
ORIGINAL_DOCSTRINGS = {"pause": "pause", "run": "run"}


class TestManualCoverage(unittest.TestCase):
    def test_every_manual_method_is_sent_by_the_sdk(self):
        import robot

        source = ""
        for module in (robot.SDK,) + tuple(
            __import__(f"robot.services.{name}", fromlist=["_"])
            for name in (
                "servo", "params", "movement", "kinematics", "io", "variables", "transparent",
                "system", "trajectory", "fieldbus", "backdrive", "force", "serial",
            )
        ):
            source += inspect.getsource(module)
        missing = [m for m in MANUAL_METHODS if f'"{m}"' not in source]
        self.assertEqual(missing, [], f"Manual methods with no SDK wrapper: {missing}")

    def test_every_public_method_sends_what_its_docstring_says(self):
        """Call each wrapper against a fake controller and compare the method sent."""
        fake = FakeController()
        fake.results["getJbiState"] = {"jbiName": "x", "runState": 0}
        robot = Robot("127.0.0.1", port=fake.port, timeout=2)
        robot.connect()
        sent = set()
        try:
            for name, func in inspect.getmembers(Robot, inspect.isfunction):
                if name.startswith("_") or not name.islower():
                    continue  # private helpers and the legacy camelCase API
                if name in {"call", "send_only", "connect", "disconnect", "execute",
                            "wait_until_stopped", "wait_for_jbi", "enable_servo"}:
                    continue
                doc = inspect.getdoc(func) or ""
                documented = [m for m in MANUAL_METHODS if f"``{m}``" in doc]
                if name in ORIGINAL_DOCSTRINGS:
                    documented = [ORIGINAL_DOCSTRINGS[name]]
                self.assertTrue(documented, f"{name} does not name its JSON-RPC method")
                before = len(fake.requests)
                args = _dummy_args(func)
                getattr(robot, name)(*args)
                sent_now = [r["method"] for r in fake.requests[before:]]
                self.assertIn(documented[0], sent_now, f"{name} sent {sent_now}")
                sent.update(sent_now)
        finally:
            robot.disconnect()
            fake.close()
        self.assertEqual(sorted(set(MANUAL_METHODS) - sent), [])


def _dummy_args(func):
    """Plausible positional arguments for a wrapper, by parameter name."""
    if func.__name__ == "tt_put_servo_joint_to_buf":
        return [[0.0] * 6]  # both arguments are optional, but one is required
    vectors = {"target_pos", "target_pose", "pose", "pose1", "pose2", "pos", "user_frame", "point",
               "cog", "vj", "v", "mid_pos", "way_point", "target_user_pose", "ref_joint_pos",
               "ref_frame", "torque_arry", "values", "reference_pos"}
    args = []
    for p in list(inspect.signature(func).parameters.values())[1:]:
        if p.default is not inspect.Parameter.empty:
            break
        if p.name in vectors:
            args.append([0.0] * 6)
        elif p.name in {"filename", "password", "send_buf"}:
            args.append("x")
        else:
            args.append(1)
    return args


if __name__ == "__main__":
    unittest.main()
