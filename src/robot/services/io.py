"""IO service (manual section 2.2.5)."""

from typing import List

from ._base import ServiceBase


class IOService(ServiceBase):
    def get_input(self, addr: int) -> int:
        """Return digital input ``addr`` (0-19, 48-51) as 0 or 1. ``getInput``"""
        return self.call("getInput", {"addr": int(addr)})

    def get_output(self, addr: int) -> int:
        """Return digital output ``addr`` (0-19, 48-51) as 0 or 1. ``getOutput``"""
        return self.call("getOutput", {"addr": int(addr)})

    def set_output(self, addr: int, status: bool) -> bool:
        """Set digital output ``addr`` (0-19, 48-49). ``setOutput``

        Remote mode only.
        """
        return self.call("setOutput", {"addr": int(addr), "status": int(bool(status))})

    def get_virtual_input(self, addr: int) -> int:
        """Return virtual input M``addr`` (0-399). ``getVirtualInput``"""
        return self.call("getVirtualInput", {"addr": int(addr)})

    def get_virtual_output(self, addr: int) -> int:
        """Return virtual output M``addr`` (400-1535). ``getVirtualOutput``"""
        return self.call("getVirtualOutput", {"addr": int(addr)})

    def set_virtual_output(self, addr: int, status: bool) -> bool:
        """Set virtual output M``addr`` (528-799). ``setVirtualOutput``

        Remote mode only.
        """
        return self.call("setVirtualOutput", {"addr": int(addr), "status": int(bool(status))})

    def get_registers(self, addr: int, length: int) -> List[int]:
        """Read ``16 * length`` virtual IOs starting at M``addr``. ``getRegisters``

        Each returned integer packs 16 consecutive virtual IOs.

        Args:
            addr: Start address, 0-1535.
            length: Number of 16-bit words, 1-96 (``addr + 16*length`` <= 1535).
        """
        return self.call("getRegisters", {"addr": int(addr), "len": int(length)})

    def get_analog_input(self, addr: int) -> float:
        """Return analog input ``addr`` (0-2) in volts. ``getAnalogInput``"""
        return self.call("getAnalogInput", {"addr": int(addr)})

    def get_analog_output(self, addr: int) -> float:
        """Return analog output ``addr`` (0-4). ``get_analog_output``"""
        return self.call("get_analog_output", {"addr": int(addr)})

    def set_analog_output(self, addr: int, value: float) -> bool:
        """Set analog output ``addr``. ``setAnalogOutput``

        Args:
            addr: 0-4.
            value: -10..10 V for addr 0-3, 0..10 V for addr 4.

        Remote mode only.
        """
        return self.call("setAnalogOutput", {"addr": int(addr), "value": float(value)})
