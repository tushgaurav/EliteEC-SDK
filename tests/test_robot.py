import json
import socket
import unittest

import _support  # noqa: F401  (adds src/ to sys.path)
from _support import FakeController

from robot import (
    CommandError,
    CoordinateSystem,
    JbiRunState,
    MethodNotFoundError,
    MotionError,
    Robot,
    RobotNotConnectedError,
    RobotState,
    RobotTimeoutError,
    UnitType,
)


class RobotTestCase(unittest.TestCase):
    def setUp(self):
        self.fake = FakeController()
        self.robot = Robot("127.0.0.1", port=self.fake.port, timeout=2.0)
        ok, message = self.robot.connect()
        self.assertTrue(ok, message)

    def tearDown(self):
        self.robot.disconnect()
        self.fake.close()


class TestConnection(unittest.TestCase):
    def test_connect_uses_configured_port(self):
        # The old connect() ignored self.port and always dialled 8055.
        fake = FakeController()
        try:
            robot = Robot("127.0.0.1", port=fake.port)
            ok, message = robot.connect()
            self.assertTrue(ok, message)
            self.assertTrue(robot.is_connected)
            robot.disconnect()
            self.assertFalse(robot.is_connected)
        finally:
            fake.close()

    def test_connect_failure_returns_false(self):
        s = socket.socket()
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
        s.close()  # nothing listens on this port now
        ok, message = Robot("127.0.0.1", port=port, timeout=1).connect()
        self.assertFalse(ok)
        self.assertIn("Cannot connect", message)

    def test_commands_before_connect_raise(self):
        robot = Robot("127.0.0.1")
        with self.assertRaises(RobotNotConnectedError):
            robot.get_robot_state()
        with self.assertRaises(RobotNotConnectedError):
            robot.execute("getRobotState")

    def test_context_manager(self):
        fake = FakeController()
        try:
            with Robot("127.0.0.1", port=fake.port) as robot:
                self.assertTrue(robot.is_connected)
            self.assertFalse(robot.is_connected)
        finally:
            fake.close()


class TestProtocol(RobotTestCase):
    def test_request_format(self):
        self.robot.get_robot_state()
        self.robot.get_input(3)
        raw = self.fake.raw_lines
        no_params = json.loads(raw[0])
        self.assertEqual(no_params["jsonrpc"], "2.0")
        self.assertEqual(no_params["method"], "getRobotState")
        self.assertEqual(no_params["params"], [])
        with_params = json.loads(raw[1])
        self.assertEqual(with_params["params"], {"addr": 3})
        self.assertNotEqual(no_params["id"], with_params["id"])

    def test_results_are_decoded(self):
        self.fake.results["get_joint_pos"] = [0.0, -90.0, 90.0, -90.0, 90.0, 0.0]
        self.assertEqual(self.robot.get_joint_pos(), [0.0, -90.0, 90.0, -90.0, 90.0, 0.0])

    def test_non_json_string_result_is_returned_as_is(self):
        # The controller's version string may not be JSON-encoded.
        reply_text = "v3.8.2"

        def handler(_):
            return reply_text

        self.fake.results["getSoftVersion"] = handler
        self.assertEqual(self.robot.get_soft_version(), "v3.8.2")

    def test_reply_split_across_packets(self):
        big = list(range(3000))
        self.fake.results["getRegisters"] = big
        self.fake.chunked.add("getRegisters")
        self.assertEqual(self.robot.get_registers(0, 96), big)

    def test_method_not_found(self):
        self.fake.errors["get_joint_temp"] = (-32601, "Method not found.")
        with self.assertRaises(MethodNotFoundError) as ctx:
            self.robot.get_joint_temp()
        self.assertEqual(ctx.exception.code, -32601)

    def test_internal_error_mentions_mode_and_ranges(self):
        self.fake.errors["setOutput"] = (-32693, "not in remote mode")
        with self.assertRaises(CommandError) as ctx:
            self.robot.set_output(1, True)
        self.assertIn("not in remote mode", str(ctx.exception))
        self.assertIn("Remote mode", str(ctx.exception))

    def test_timeout_then_late_reply_is_discarded(self):
        self.fake.delays["clearAlarm"] = 0.6
        with self.assertRaises(RobotTimeoutError):
            self.robot.call("clearAlarm", timeout=0.2)
        # The late clearAlarm reply arrives before this one and must be skipped.
        self.fake.results["getRobotMode"] = 2
        self.assertEqual(self.robot.get_robot_mode(), 2)
        self.assertTrue(self.robot.is_connected)

    def test_send_only_does_not_wait(self):
        self.fake.silent.add("tt_put_servo_joint_to_buf")
        self.robot.transparent_transmission_init(400, 10, 0.1, response_enable=False)
        self.assertEqual(self.fake.last("transparent_transmission_init")["params"]["response_enable"], 0)
        for i in range(5):
            self.assertIsNone(self.robot.tt_put_servo_joint_to_buf([i, 0, 0, 0, 0, 0]))
        self.fake.results["get_transparent_transmission_state"] = 1
        self.assertTrue(self.robot.get_transparent_transmission_state())

    def test_send_only_reply_is_discarded_if_sent_anyway(self):
        self.robot.start_push_force(return_flag=False)
        self.assertIs(self.fake.last("start_push_force")["params"]["return_flag"], False)
        self.robot.push_external_force(70000, [1, 2, 3, 4, 5, 6])  # fake replies anyway
        self.fake.results["get_force_ctrl_mode"] = 2
        self.assertEqual(self.robot.get_force_ctrl_mode(), 2)
        # The round trip above guarantees the earlier send-only request has arrived.
        self.assertEqual(self.fake.last("push_external_force")["params"]["index"], 70000 % 65536)


class TestParameters(RobotTestCase):
    def test_optional_params_are_omitted(self):
        self.robot.move_by_joint([0, 0, 0, 0, 0, 0], speed=30)
        self.assertEqual(self.fake.last("moveByJoint")["params"], {"targetPos": [0.0] * 6, "speed": 30.0})

    def test_condition_and_acc_params(self):
        self.robot.move_by_line((1, 2, 3, 4, 5, 6), 200, speed_type=0, acc=50, cond_type=0, cond_num=7, cond_value=1)
        self.assertEqual(
            self.fake.last("moveByLine")["params"],
            {
                "targetPos": [1.0, 2.0, 3.0, 4.0, 5.0, 6.0],
                "speed": 200.0,
                "speed_type": 0,
                "acc": 50,
                "cond_type": 0,
                "cond_num": 7,
                "cond_value": 1,
            },
        )

    def test_get_tcp_pose_coordinate_needs_tool(self):
        self.robot.get_tcp_pose(coordinate_num=1, unit_type=UnitType.DEGREE)
        self.assertEqual(
            self.fake.last("get_tcp_pose")["params"], {"coordinate_num": 1, "tool_num": -1, "unit_type": 0}
        )

    def test_enums_are_returned(self):
        self.fake.results["getRobotState"] = 3
        self.fake.results["getCurrentCoord"] = 1
        self.assertIs(self.robot.get_robot_state(), RobotState.RUNNING)
        self.assertEqual(self.robot.get_robot_state(), 3)
        self.assertIs(self.robot.get_current_coord(), CoordinateSystem.BASE)

    def test_unknown_enum_value_passes_through(self):
        self.fake.results["getRobotState"] = 42
        self.assertEqual(self.robot.get_robot_state(), 42)

    def test_drag_teach_switch_key(self):
        self.robot.drag_teach_switch(True)
        self.assertEqual(self.fake.last("drag_teach_switch")["params"], {"switch": 1})

    def test_trajectory_misspelled_key(self):
        self.robot.start_push_pos(10, 0, [0] * 6, [0] * 6)
        self.assertEqual(self.fake.last("start_push_pos")["params"]["path_lenth"], 10)

    def test_register_writes_send_length(self):
        self.robot.set_profinet_float_output_registers(2, [1.5, 2.5])
        self.assertEqual(
            self.fake.last("set_profinet_float_output_registers")["params"],
            {"addr": 2, "length": 2, "value": [1.5, 2.5]},
        )

    def test_numpy_like_values(self):
        class FakeArray:
            def __init__(self, values):
                self.values = values

            def __iter__(self):
                return iter(self.values)

            def tolist(self):
                return list(self.values)

        self.robot.move_by_speed_j(FakeArray([1, 2, 3, 4, 5, 6]), acc=20, t=1)
        self.assertEqual(self.fake.last("moveBySpeedj")["params"]["vj"], [1.0, 2.0, 3.0, 4.0, 5.0, 6.0])


class TestWaiting(RobotTestCase):
    def _states(self, *states):
        sequence = list(states)

        def next_state(_):
            return sequence.pop(0) if len(sequence) > 1 else sequence[0]

        self.fake.results["getRobotState"] = next_state

    def test_wait_true_blocks_until_stopped(self):
        self._states(0, 3, 3, 3, 0)
        self.assertTrue(self.robot.move_by_joint([0] * 6, speed=10, wait=True, timeout=5))
        self.assertGreaterEqual(self.fake.methods().count("getRobotState"), 5)

    def test_wait_raises_on_fault(self):
        self._states(3, 3, 5)
        with self.assertRaises(MotionError) as ctx:
            self.robot.move_by_joint([0] * 6, speed=10, wait=True, timeout=5)
        self.assertEqual(ctx.exception.state, RobotState.COLLISION)

    def test_wait_skipped_when_motion_rejected(self):
        self.fake.results["moveByJoint"] = False
        self.assertFalse(self.robot.move_by_joint([0] * 6, speed=10, wait=True))
        self.assertNotIn("getRobotState", self.fake.methods())

    def test_wait_until_stopped_timeout(self):
        self._states(3)
        with self.assertRaises(TimeoutError):
            self.robot.wait_until_stopped(timeout=0.2)

    def test_jbi_state(self):
        self.fake.results["getJbiState"] = {"jbiName": "test", "runState": 3}
        status = self.robot.get_jbi_state()
        self.assertEqual(status.name, "test")
        self.assertIs(status.state, JbiRunState.RUNNING)


class TestLegacyApi(RobotTestCase):
    """The camelCase methods from 0.0.x keep working, minus their crashes."""

    def test_get_variable(self):
        # Used to pass the socket as the command name.
        self.fake.results["getSysVarB"] = 7
        request_id, value = self.robot.getVariable("SysVarB", 1)
        self.assertEqual(value, 7)
        self.assertIsInstance(request_id, int)
        self.assertEqual(self.fake.last("getSysVarB")["params"], {"addr": 1})

    def test_set_variable(self):
        _, result = self.robot.setVariable("SysVarI", 2, 5)
        self.assertTrue(result)
        self.assertEqual(self.fake.last("setSysVarI")["params"], {"addr": 2, "value": 5})

    def test_set_servo_status(self):
        # Used to pass the socket as the command name.
        _, result = self.robot.setServoStatus(1)
        self.assertTrue(result)
        self.assertEqual(self.fake.last("set_servo_status")["params"], {"status": 1})

    def test_stop_pause_run_return_bool(self):
        # Used to crash unpacking a 2-item list into 3 names.
        self.assertIs(self.robot.stopOperation(), True)
        self.assertIs(self.robot.pause(), True)
        self.assertIs(self.robot.run(), True)
        self.assertEqual(self.fake.methods(), ["stop", "pause", "run"])

    def test_get_jbi_state(self):
        # Used to pass the socket as the command name.
        self.fake.results["getJbiState"] = {"jbiName": "x", "runState": 0}
        _, result = self.robot.getJbiState()
        self.assertEqual(result, {"jbiName": "x", "runState": 0})

    def test_status_strings(self):
        self.fake.results["getRobotState"] = 4
        self.fake.results["getRobotMode"] = 2
        self.assertEqual(self.robot.getStatus(), "ALARM")
        self.assertEqual(self.robot.getRobotMode(), "REMOTE")

    def test_collision_status_uses_documented_method(self):
        # Used to call "getCollisionEnable", which is not in the manual.
        self.fake.results["get_collision_enable_status"] = 1
        self.assertTrue(self.robot.getCollisionStatus())
        self.robot.setCollisionDetection(True)
        self.assertEqual(self.fake.last("setCollisionEnable")["params"], {"enable": 1})

    def test_run_jbi_checks_existence(self):
        self.fake.results["checkJbiExist"] = 0
        with self.assertRaises(Exception):
            self.robot.runJbi("missing")
        self.fake.results["checkJbiExist"] = 1
        _, result = self.robot.runJbi("present")
        self.assertTrue(result)

    def test_send_cmd_never_raises(self):
        self.fake.errors["bogus"] = (-32601, "Method not found.")
        ok, error, _ = self.robot.sendCMD("bogus")
        self.assertFalse(ok)
        self.assertEqual(error["code"], -32601)
        ok, result, _ = self.robot.sendCMD("getSysVarD", {"addr": 0})
        self.assertTrue(ok)

    def test_execute_raises_on_error(self):
        self.fake.errors["bogus"] = (-32601, "Method not found.")
        with self.assertRaises(MethodNotFoundError):
            self.robot.execute("bogus")


if __name__ == "__main__":
    unittest.main()
