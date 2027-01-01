"""Time-stamped trajectory service (manual section 2.2.9).

Upload a sequence of points with timestamps, verify it, then play it back::

    robot.start_push_pos(path_length=len(points), pos_type=0,
                         ref_joint_pos=robot.get_joint_pos(), ref_frame=[0] * 6)
    for i, p in enumerate(points):
        robot.push_pos(timestamp=i * 0.002, pos=p)   # first timestamp must be 0
    robot.stop_push_pos()
    assert robot.check_trajectory() == TrajectoryCheck.OK
    robot.start_trajectory(speed_percent=50)

The uploaded trajectory can be replayed until :meth:`flush_trajectory` or a
new :meth:`start_push_pos` clears it.
"""

from typing import Optional, Sequence

from ..enums import TrajectoryCheck, to_enum
from ._base import ServiceBase, floats


class TrajectoryService(ServiceBase):
    _push_pos_response = True

    def start_push_pos(
        self,
        path_length: int,
        pos_type: int,
        ref_joint_pos: Sequence[float],
        ref_frame: Sequence[float],
        ret_flag: bool = True,
    ) -> bool:
        """Begin uploading a trajectory. ``start_push_pos``

        Args:
            path_length: Number of points that will be pushed (>= 3).
            pos_type: 0 = joint points, 1 = Cartesian poses.
            ref_joint_pos: Reference joints for the inverse solution of the
                first point when pushing poses.
            ref_frame: Frame of the pushed poses; ``[0]*6`` for the base frame.
            ret_flag: If False, :meth:`push_pos` gets no reply (faster upload).
                The SDK remembers this setting.
        """
        result = self.call(
            "start_push_pos",
            {
                "path_lenth": int(path_length),  # sic: the controller's key is misspelled
                "pos_type": int(pos_type),
                "ref_joint_pos": floats(ref_joint_pos),
                "ref_frame": floats(ref_frame),
                "ret_flag": int(bool(ret_flag)),
            },
        )
        self._push_pos_response = bool(ret_flag)
        return result

    def push_pos(self, timestamp: float, pos: Sequence[float], response: Optional[bool] = None):
        """Upload one point. ``push_pos``

        Args:
            timestamp: Seconds from the start; 0 for the first point, then increasing.
            pos: Joint angles or pose, matching ``pos_type``.
            response: Whether to wait for a reply; defaults to ``ret_flag``.

        Returns:
            True/False from the controller, or None when no reply is expected.
        """
        payload = {"timestamp": float(timestamp), "pos": floats(pos)}
        if response is None:
            response = self._push_pos_response
        if response:
            return self.call("push_pos", payload)
        self.send_only("push_pos", payload)
        return None

    def stop_push_pos(self) -> bool:
        """Finish uploading. True only if every pushed point was valid. ``stop_push_pos``"""
        return self.call("stop_push_pos")

    def check_trajectory(self) -> TrajectoryCheck:
        """Validate the uploaded trajectory. ``check_trajectory``"""
        return to_enum(TrajectoryCheck, self.call("check_trajectory"))

    def start_trajectory(self, speed_percent: float) -> bool:
        """Play the uploaded trajectory at ``speed_percent`` % (>= 0.1). ``start_trajectory``"""
        return self.call("start_trajectory", {"speed_percent": float(speed_percent)})

    def pause_trajectory(self) -> bool:
        """``pause_trajectory``"""
        return self.call("pause_trajectory")

    def resume_trajectory(self) -> bool:
        """``resume_trajectory``"""
        return self.call("resume_trajectory")

    def stop_trajectory(self) -> bool:
        """``stop_trajectory``"""
        return self.call("stop_trajectory")

    def flush_trajectory(self) -> bool:
        """Discard the uploaded trajectory. ``flush_trajectory``"""
        return self.call("flush_trajectory")
