"""PROFINET (manual 2.2.10) and EtherNet/IP (manual 2.2.12) registers.

There are 32 registers of each kind; ``addr + length`` must not exceed 32.
The setters take the values as a list and send ``length = len(values)``.
"""

from typing import List, Sequence

from ._base import ServiceBase, floats, ints


def _read(addr, length):
    return {"addr": int(addr), "length": int(length)}


def _write(addr, values):
    return {"addr": int(addr), "length": len(values), "value": values}


class ProfinetService(ServiceBase):
    def get_profinet_int_input_registers(self, addr: int, length: int) -> List[int]:
        """``get_profinet_int_input_registers``"""
        return self.call("get_profinet_int_input_registers", _read(addr, length))

    def get_profinet_int_output_registers(self, addr: int, length: int) -> List[int]:
        """``get_profinet_int_output_registers``"""
        return self.call("get_profinet_int_output_registers", _read(addr, length))

    def get_profinet_float_input_registers(self, addr: int, length: int) -> List[float]:
        """``get_profinet_float_input_registers``"""
        return self.call("get_profinet_float_input_registers", _read(addr, length))

    def get_profinet_float_output_registers(self, addr: int, length: int) -> List[float]:
        """``get_profinet_float_output_registers``"""
        return self.call("get_profinet_float_output_registers", _read(addr, length))

    def set_profinet_int_output_registers(self, addr: int, values: Sequence[int]) -> bool:
        """``set_profinet_int_output_registers`` -- Remote mode only."""
        return self.call("set_profinet_int_output_registers", _write(addr, ints(values)))

    def set_profinet_float_output_registers(self, addr: int, values: Sequence[float]) -> bool:
        """``set_profinet_float_output_registers`` -- Remote mode only."""
        return self.call("set_profinet_float_output_registers", _write(addr, floats(values)))


class EthernetIPService(ServiceBase):
    """All EtherNet/IP commands need controller v3.5.2+."""

    def get_eip_int_input_registers(self, addr: int, length: int) -> List[int]:
        """``get_eip_int_input_registers``"""
        return self.call("get_eip_int_input_registers", _read(addr, length))

    def get_eip_int_output_registers(self, addr: int, length: int) -> List[int]:
        """``get_eip_int_output_registers``"""
        return self.call("get_eip_int_output_registers", _read(addr, length))

    def get_eip_float_input_registers(self, addr: int, length: int) -> List[float]:
        """``get_eip_float_input_registers``"""
        return self.call("get_eip_float_input_registers", _read(addr, length))

    def get_eip_float_output_registers(self, addr: int, length: int) -> List[float]:
        """``get_eip_float_output_registers``"""
        return self.call("get_eip_float_output_registers", _read(addr, length))

    def set_eip_int_output_registers(self, addr: int, values: Sequence[int]) -> bool:
        """``set_eip_int_output_registers``"""
        return self.call("set_eip_int_output_registers", _write(addr, ints(values)))

    def set_eip_float_output_registers(self, addr: int, values: Sequence[float]) -> bool:
        """``set_eip_float_output_registers`` -- Remote mode only."""
        return self.call("set_eip_float_output_registers", _write(addr, floats(values)))
