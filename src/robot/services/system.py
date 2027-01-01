"""System service (manual section 2.2.8)."""

from ._base import ServiceBase


class SystemService(ServiceBase):
    def get_soft_version(self) -> str:
        """Return the controller software version. ``getSoftVersion``"""
        return self.call("getSoftVersion")

    def get_joint_version(self, axis: int) -> str:
        """Return the servo firmware version of ``axis`` (0-7 for axes 1-8). ``getJointVersion``"""
        return self.call("getJointVersion", {"axis": int(axis)})
