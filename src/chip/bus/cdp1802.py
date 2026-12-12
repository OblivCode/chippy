"""External bus operations required by an RCA CDP1802."""

from typing import Protocol

from .base import MemoryBus


class CDP1802Bus(MemoryBus, Protocol):
    """A 16-bit address space, eight-bit data and seven numbered I/O ports.

    The machine implements the actual devices and address mapping.
    Port methods describe a transfer during one CPU execute cycle.
    """

    def input(self, port: int) -> int:
        """Read a byte supplied by the device on port 1 through 7."""
        ...

    def output(self, port: int, value: int) -> None:
        """Send a byte to the device on port 1 through 7."""
        ...
