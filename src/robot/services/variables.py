"""Variable service (manual section 2.2.6).

System variables (address 0-255):

* B: int 0..2147483647
* I: int -32767..32767
* D: double -1e9..1e9
* P: joint position (degrees)
* V: Cartesian pose ``[x, y, z, rx, ry, rz]`` (rx/ry/rz in radians)

All setters are Remote mode only. Call :meth:`save_var_data` to persist values.
"""

from typing import List, Sequence

from ._base import ServiceBase, floats


class VariableService(ServiceBase):
    def get_sys_var_b(self, addr: int) -> int:
        """``getSysVarB``"""
        return self.call("getSysVarB", {"addr": int(addr)})

    def set_sys_var_b(self, addr: int, value: int) -> bool:
        """``setSysVarB``"""
        return self.call("setSysVarB", {"addr": int(addr), "value": int(value)})

    def get_sys_var_i(self, addr: int) -> int:
        """``getSysVarI``"""
        return self.call("getSysVarI", {"addr": int(addr)})

    def set_sys_var_i(self, addr: int, value: int) -> bool:
        """``setSysVarI``"""
        return self.call("setSysVarI", {"addr": int(addr), "value": int(value)})

    def get_sys_var_d(self, addr: int) -> float:
        """``getSysVarD``"""
        return self.call("getSysVarD", {"addr": int(addr)})

    def set_sys_var_d(self, addr: int, value: float) -> bool:
        """``setSysVarD``"""
        return self.call("setSysVarD", {"addr": int(addr), "value": float(value)})

    def get_sys_var_p_state(self, addr: int) -> bool:
        """Return True if P variable ``addr`` is in use. ``getSysVarPState``"""
        return bool(self.call("getSysVarPState", {"addr": int(addr)}))

    def get_sys_var_p(self, addr: int) -> List[float]:
        """``getSysVarP``"""
        return self.call("getSysVarP", {"addr": int(addr)})

    def set_sys_var_p(self, addr: int, pos: Sequence[float]) -> bool:
        """Set P variable ``addr`` to the joint angles ``pos``. ``setSysVarP`` (v2.15.2+)"""
        return self.call("setSysVarP", {"addr": int(addr), "pos": floats(pos)})

    def get_sys_var_v(self, addr: int) -> List[float]:
        """``getSysVarV``"""
        return self.call("getSysVarV", {"addr": int(addr)})

    def set_sys_var_v(self, addr: int, pose: Sequence[float]) -> bool:
        """Set V variable ``addr`` to the pose ``pose``. ``setSysVarV`` (v2.15.2+)"""
        return self.call("setSysVarV", {"addr": int(addr), "pose": floats(pose)})

    def save_var_data(self) -> bool:
        """Persist the system variables. ``save_var_data``"""
        return self.call("save_var_data")
