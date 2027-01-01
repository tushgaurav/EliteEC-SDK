import struct
import unittest

import _support  # noqa: F401  (adds src/ to sys.path)
from _support import StreamServer

from robot import CycleMode, RobotMode, RobotMonitor, RobotState, read_logs, read_raw_logs
from robot.monitor import _FORMAT, MATCHING_WORD, PACKET_SIZE, MonitorData


def make_packet(timestamp=1_700_000_000_000, state=3, joint0=12.5, digital_input=0b101):
    values = [PACKET_SIZE, timestamp, 2]  # message size, timestamp, cycle mode
    values += [joint0] + [0.0] * 7  # joint_pos
    values += [100.0, 200.0, 300.0, 0.1, 0.2, 0.3]  # tcp_pose
    values += [0.0] * 6  # user_pose
    values += [0.0] * 8  # torque
    values += [state, 1, 1]  # robot_state, servo_ready, can_motor_run
    values += [0] * 8  # motor_speed
    values += [2]  # robot_mode
    values += [0.0] * 3 + [0.0] * 5  # analog in / out
    values += [digital_input, 0]  # digital in / out
    values += [0]  # collision
    values += [0.0] * 12  # flange poses
    values += [0, 55.5]  # emergency stop, tcp speed
    values += [0.0] * 8 + [0.0] + [0.0] * 8  # joint speed, tcp acc, joint acc
    values += [36.6] * 6  # joint temperature
    values += [0.0] * 18  # joint torque, ext joint torques, ext tcp force
    values += [1]  # drag state
    values += [MATCHING_WORD]
    return struct.pack(_FORMAT, *values)


class TestMonitorData(unittest.TestCase):
    def test_decode(self):
        data = MonitorData.from_bytes(make_packet())
        self.assertTrue(data.is_valid)
        self.assertEqual(data.message_size, 1024)
        self.assertIs(data.robot_state, RobotState.RUNNING)
        self.assertIs(data.robot_mode, RobotMode.REMOTE)
        self.assertIs(data.cycle_mode, CycleMode.CONTINUOUS)
        self.assertEqual(data.joint_pos[0], 12.5)
        self.assertEqual(len(data.joint_pos), 8)
        self.assertEqual(data.tcp_pose, [100.0, 200.0, 300.0, 0.1, 0.2, 0.3])
        self.assertTrue(data.servo_ready)
        self.assertEqual(data.tcp_speed, 55.5)
        self.assertEqual(data.joint_temperature, [36.6] * 6)
        self.assertTrue(data.drag_state)
        self.assertTrue(data.digital_input_bit(0))
        self.assertFalse(data.digital_input_bit(1))
        self.assertTrue(data.digital_input_bit(2))
        self.assertEqual(data.datetime.year, 2023)

    def test_wrong_length(self):
        with self.assertRaises(ValueError):
            MonitorData.from_bytes(b"\x00" * 10)


class TestRobotMonitor(unittest.TestCase):
    def test_read_in_order(self):
        server = StreamServer(make_packet(joint0=1.0) + make_packet(joint0=2.0))
        try:
            with RobotMonitor("127.0.0.1", port=server.port) as mon:
                self.assertEqual(mon.read().joint_pos[0], 1.0)
                self.assertEqual(mon.read().joint_pos[0], 2.0)
        finally:
            server.close()

    def test_read_latest_skips_backlog(self):
        packets = b"".join(make_packet(joint0=float(i)) for i in range(5))
        server = StreamServer(packets)
        try:
            with RobotMonitor("127.0.0.1", port=server.port) as mon:
                server.connected.wait(2)
                import time

                time.sleep(0.6)  # let all five packets arrive
                self.assertEqual(mon.read_latest().joint_pos[0], 4.0)
        finally:
            server.close()

    def test_resyncs_after_junk(self):
        server = StreamServer(b"\x01\x02\x03garbage" + make_packet(joint0=9.0))
        try:
            with RobotMonitor("127.0.0.1", port=server.port) as mon:
                self.assertEqual(mon.read().joint_pos[0], 9.0)
        finally:
            server.close()


class TestLogs(unittest.TestCase):
    def test_read_logs_sends_type_and_count(self):
        server = StreamServer(b"line 1\nline 2\n")
        try:
            text = read_logs("127.0.0.1", log_type="Warning", lines=20, port=server.port, idle_timeout=0.5)
        finally:
            server.close()
        self.assertEqual(text, "line 1\nline 2\n")
        self.assertTrue(server.received.startswith(b"Type=Warning\n20\n"))

    def test_read_raw_logs(self):
        server = StreamServer(b"raw\n")
        try:
            text = read_raw_logs("127.0.0.1", lines="all", port=server.port, idle_timeout=0.5)
        finally:
            server.close()
        self.assertEqual(text, "raw\n")
        self.assertTrue(server.received.startswith(b"all\n"))

    def test_invalid_log_type(self):
        with self.assertRaises(ValueError):
            read_logs("127.0.0.1", log_type="Debug")


if __name__ == "__main__":
    unittest.main()
