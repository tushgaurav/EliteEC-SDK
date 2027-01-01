# Elite EC Series Python SDK

A Python SDK for Elite Robots EC series cobots (EC63, EC66, EC612, EC616, ...),
based on the *ELITE ROBOTS EC Series SDK-Socket Script Manual* (v3.8.2).

It covers all three socket interfaces of the controller:

| Port | Interface | In this SDK |
| ---- | --------- | ----------- |
| 8055 | Control (JSON-RPC) | `Robot`: every command in the manual (~180) |
| 8056 | Monitor (1024-byte status packets every ~8 ms) | `RobotMonitor` / `MonitorData` |
| 8058 / 8059 | Log / raw log | `read_logs()` / `read_raw_logs()` |

No third-party dependencies. Python 3.8+.

## Installation

```bash
pip install elite-ec-sdk
```

or from a checkout:

```bash
pip install -e .
```

Then check the connection to your robot with:

```bash
test-connection        # or: python -m robot
```

## Quick start

> Most write and motion commands only work while the robot is in **Remote
> mode** (switch it on the teach pendant). Read-only commands work in any mode.

```python
from robot import Robot, RobotState, UnitType

with Robot("192.168.1.200") as bot:          # connects; disconnects on exit
    print(bot.get_robot_state())              # RobotState.STOP
    print(bot.get_soft_version())
    print(bot.get_joint_pos())                # [j1, ..., j6] in degrees
    print(bot.get_tcp_pose(unit_type=UnitType.DEGREE))

    bot.enable_servo()                        # sync encoders + servo on

    home = [0, -90, 90, -90, 90, 0]
    bot.move_by_joint(home, speed=20, wait=True)   # blocks until the move is done

    # Linear move to a Cartesian pose: solve IK, then move.
    pose = bot.get_tcp_pose()
    pose[2] += 50                                    # 50 mm up
    joints = bot.inverse_kinematic(pose, reference_pos=bot.get_joint_pos())
    bot.move_by_line(joints, speed=100, wait=True)
```

Without the `with` block:

```python
bot = Robot("192.168.1.200")
ok, message = bot.connect()
print(message)
...
bot.disconnect()
```

## API overview

Method names are the snake_case form of the manual's JSON-RPC method names, so
the manual doubles as the reference: `getSysVarB` is `get_sys_var_b()`,
`moveByLineCoord` is `move_by_line_coord()`, and `get_tcp_pose` stays
`get_tcp_pose()`. Every method's docstring names the JSON-RPC method it sends.

| Manual section | Examples |
| -------------- | -------- |
| 2.2.1 Servo | `get_servo_status`, `set_servo_status`, `clear_alarm`, `sync_motor_status`, `enable_servo` |
| 2.2.2 Parameters | `get_robot_state`, `get_robot_mode`, `get_joint_pos`, `get_tcp_pose`, `get_tcp_force`, `get_joint_temp`, `set_user_frame`, `cmd_set_tcp`, `cmd_set_payload`, `set_safety_params`, `drag_teach_switch`, ... |
| 2.2.3 Movement | `move_by_joint`, `move_by_line`, `move_by_arc`, `move_by_line_coord`, `add_path_point` + `move_by_path`, `jog`, `move_by_speed_j`/`l`, `stop`, `pause`, `run`, `set_speed`, `run_jbi`, `get_jbi_state` |
| 2.2.4 Kinematics | `inverse_kinematic`, `positive_kinematic`, `convert_pose_from_cart_to_user`, `pose_mul`, `pose_inv` |
| 2.2.5 IO | `get_input`, `set_output`, `get/set_virtual_output`, `get_registers`, `get/set_analog_output` |
| 2.2.6 Variables | `get/set_sys_var_b`, `_i`, `_d`, `_p`, `_v`, `save_var_data` |
| 2.2.7 Transparent transmission | `transparent_transmission_init`, `tt_put_servo_joint_to_buf`, ... |
| 2.2.8 System | `get_soft_version`, `get_joint_version` |
| 2.2.9 Timed trajectories | `start_push_pos`, `push_pos`, `check_trajectory`, `start_trajectory`, ... |
| 2.2.10 / 2.2.12 Fieldbus | `get/set_profinet_*_registers`, `get/set_eip_*_registers` |
| 2.2.11 Backdrive | `enter_backdrive`, `exit_backdrive`, `reset_robot_status`, ... |
| 2.2.13 External force sensor | `start_push_force`, `push_external_force`, `stop_push_force` |
| 2.2.14 / 2.2.15 Serial ports | `open_serial_port`, `send_serial_port`, `recv_serial_port`, `open_tci`, ... |
| 2.2.16 Force control | `start_force_mode`, `end_force_mode`, `zero_force_sensor` |

For anything not wrapped, send the raw command:

```python
bot.call("getSysVarB", {"addr": 0})
```

### Enums

Integer codes come back as `IntEnum` members (`RobotState`, `RobotMode`,
`CoordinateSystem`, `JbiRunState`, ...). They compare equal to plain integers,
and every method that takes one also accepts the integer.

### Waiting for motion

Motion commands return as soon as the controller accepts them. Pass
`wait=True` to block until the robot stops; this raises `MotionError` if the
motion ends in an alarm, collision or emergency stop. You can also call
`bot.wait_until_stopped(timeout=...)` or `bot.wait_for_jbi()` directly.

### Errors

| Exception | When |
| --------- | ---- |
| `CommandError` | The controller rejected the command (`.code`, `.message`). Code -32693 usually means a parameter is out of range or the robot is not in Remote mode. |
| `MethodNotFoundError` | The controller does not know the command (typo, or firmware too old). |
| `RobotTimeoutError` | No reply within `timeout` seconds (default 5). |
| `RobotConnectionError` | The connection failed or was lost. |
| `RobotNotConnectedError` | A command was sent before `connect()`. |

All derive from `EliteError`. Commands that the manual documents as returning
true/false (most setters and motions) return that value, so check it.

## Monitor interface (port 8056)

```python
from robot import RobotMonitor

with RobotMonitor("192.168.1.200") as mon:
    data = mon.read_latest()           # newest packet, skipping any backlog
    print(data.robot_state, data.joint_pos, data.tcp_pose)
    print(data.tcp_speed, data.joint_temperature, data.ext_tcp_force_in_tool)
    print(data.digital_input_bit(3))

    for data in mon:                   # every packet, ~125 Hz
        ...
```

## Logs (ports 8058 / 8059)

```python
from robot import read_logs, read_raw_logs

print(read_logs("192.168.1.200", log_type="Error", lines=50))
print(read_raw_logs("192.168.1.200", lines=10))
```

## Upgrading from 0.0.x

The 0.0.x methods still work and return the same shapes: `connect`,
`disconnect`, `execute`, `sendCMD`, `getStatus`, `getRobotMode`,
`getCollisionStatus`, `setCollisionDetection`, `getVariable`, `setVariable`,
`setServoStatus`, `stopOperation`, `pause`, `run`, `setSpeed`,
`checkJbiExist`, `runJbi` and `getJbiState`. Several of them crashed in 0.0.2
and are fixed. Behaviour changes:

* `connect()` now uses the `port` passed to `Robot(...)` (it always used 8055).
* `execute()` raises `RobotNotConnectedError` instead of returning
  `[False, "Robot not connected."]`.
* `getCollisionStatus()` now calls `get_collision_enable_status` (the old
  `getCollisionEnable` command does not exist). Use `get_collision_state()`
  to check whether a collision happened.
* Error code -32693 raises `CommandError`. The message now says to check
  parameter ranges as well as Remote mode, because the code is not specific
  to Remote mode.

## Development

```bash
python -m unittest discover -s tests -t tests      # or: pytest
```

The tests run against an in-process fake controller, so no robot is needed.
`tests/test_manual_coverage.py` checks that every JSON-RPC method in the
manual is wrapped and sends the right method name.

## License

MIT
