"""Memory layout and initialization specifications."""

from dataclasses import dataclass


@dataclass(frozen=True)
class MemoryRegion:
    """Legacy allocated address range and its runtime write permission.

    Physical hardware profiles now leave address decoding to their bus.
    """

    address: int
    size: int
    writable: bool


@dataclass(frozen=True)
class MemoryInitialisation:
    """Load externally supplied bytes into a physical RAM component.

    The address is local to the named RAM component, not a CPU bus
    address. This allows loading before the startup ROM overlay releases.
    """

    target: str
    address: int
    source: str
    size: int
