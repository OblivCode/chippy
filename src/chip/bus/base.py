"""Processor bus contract and reusable address routing."""

from operator import index
from typing import Protocol

from .device import BusDevice


class MemoryBus(Protocol):
    """Route memory accesses without exposing machine-specific storage."""

    def read(self, address: int) -> int:
        """Read one addressable memory unit at the given address."""
        ...

    def write(self, address: int, value: int) -> None:
        """Write one addressable memory unit at the given address."""
        ...


class Bus:
    """Route addressed transfers to connected devices.

    Each dictionary entry contains a device and its inclusive CPU address
    range. The bus owns a copy of the registry, not the devices themselves.
    Subclasses may override address resolution for hardware-specific rules.
    """

    def __init__(
        self, devices: dict[str, tuple[BusDevice, tuple[int, int]]]
    ) -> None:
        """Store the connected devices and validate their normal mappings."""
        self.devices = devices.copy()

        # Reject ambiguous mappings. A child bus can implement intentional
        # overlays or bank switching separately from the ordinary ranges.
        previous_end = -1
        for start, end in sorted(bounds for _, bounds in self.devices.values()):
            if start < 0 or end < start:
                raise ValueError("Invalid bus address range")
            if start <= previous_end:
                raise ValueError("Overlapping bus address ranges")
            previous_end = end

    def _resolve_address(self, address: int) -> tuple[BusDevice, int]:
        """Find the selected device and translate to a local address."""
        address = index(address)
        for device, (start, end) in self.devices.values():
            if start <= address <= end:
                return device, address - start

        raise ValueError(f"Unmapped address: {address:#x}")

    def read(self, address: int) -> int:
        """Route a read to the selected device."""
        device, offset = self._resolve_address(address)
        return device.read(offset)

    def write(self, address: int, value: int) -> None:
        """Route a write to the selected device."""
        device, offset = self._resolve_address(address)
        device.write(offset, value)
