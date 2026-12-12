"""Contracts for processor access to the machine address space."""

from typing import Protocol


class MemoryBus(Protocol):
    """Route memory accesses without exposing machine-specific storage."""

    def read(self, address: int) -> int:
        """Read one addressable memory unit at the given address."""
        ...

    def write(self, address: int, value: int) -> None:
        """Write one addressable memory unit at the given address."""
        ...
