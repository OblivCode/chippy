"""Contract for devices accessed through an addressable bus."""

from typing import Protocol


class BusDevice(Protocol):
    """A device accepting reads and writes at its local addresses."""

    def read(self, address: int) -> int:
        """Read one addressable unit from the device."""
        ...

    def write(self, address: int, value: int) -> None:
        """Handle a write to the device according to its hardware behaviour."""
        ...
