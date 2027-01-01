"""Kinematics service (manual section 2.2.4).

These are pure computations on the controller; they do not move the robot.
"""

from typing import List, Optional, Sequence

from ..enums import UnitType
from ._base import ServiceBase, floats, opt_int, params


class KinematicsService(ServiceBase):
    def inverse_kinematic(
        self,
        target_pose: Sequence[float],
        reference_pos: Optional[Sequence[float]] = None,
        unit_type: Optional[UnitType] = None,
    ) -> List[float]:
        """Return the joint angles that reach ``target_pose``. ``inverseKinematic``

        Args:
            target_pose: ``[x, y, z, rx, ry, rz]`` in the base frame.
            reference_pos: Joint angles used to pick among multiple solutions;
                usually the current joints from :meth:`get_joint_pos`.
            unit_type: Unit of rx/ry/rz in ``target_pose`` (radians when omitted).
        """
        return self.call(
            "inverseKinematic",
            params(
                targetPose=floats(target_pose),
                referencePos=None if reference_pos is None else floats(reference_pos),
                unit_type=opt_int(unit_type),
            ),
        )

    def positive_kinematic(self, target_pos: Sequence[float], unit_type: Optional[UnitType] = None) -> List[float]:
        """Return the TCP pose for the joint angles ``target_pos`` (forward kinematics). ``positiveKinematic``"""
        return self.call("positiveKinematic", params(targetPos=floats(target_pos), unit_type=opt_int(unit_type)))

    def convert_pose_from_cart_to_user(
        self, target_pose: Sequence[float], user_no: int, unit_type: Optional[UnitType] = None
    ) -> List[float]:
        """Convert a base-frame pose to user frame ``user_no``. ``convertPoseFromCartToUser``"""
        return self.call(
            "convertPoseFromCartToUser",
            params(targetPose=floats(target_pose), userNo=user_no, unit_type=opt_int(unit_type)),
        )

    def convert_pose_from_user_to_cart(
        self, target_pose: Sequence[float], user_no: int, unit_type: Optional[UnitType] = None
    ) -> List[float]:
        """Convert a pose in user frame ``user_no`` to the base frame. ``convertPoseFromUserToCart``"""
        return self.call(
            "convertPoseFromUserToCart",
            params(targetPose=floats(target_pose), userNo=user_no, unit_type=opt_int(unit_type)),
        )

    def pose_mul(
        self, pose1: Sequence[float], pose2: Sequence[float], unit_type: Optional[UnitType] = None
    ) -> List[float]:
        """Return the pose product ``pose1 * pose2``. ``poseMul``"""
        return self.call("poseMul", params(pose1=floats(pose1), pose2=floats(pose2), unit_type=opt_int(unit_type)))

    def pose_inv(self, pose: Sequence[float], unit_type: Optional[UnitType] = None) -> List[float]:
        """Return the inverse of ``pose``. ``poseInv``"""
        return self.call("poseInv", params(pose=floats(pose), unit_type=opt_int(unit_type)))
