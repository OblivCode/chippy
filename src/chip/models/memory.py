from dataclasses import dataclass


@dataclass(frozen=True)
class MemoryRegion:
    """Allocated address range and its runtime write permission."""

    address: int
    size: int
    writable: bool


@dataclass(frozen=True)
class MemoryInitialisation:
    """Bytes loaded at an absolute address during machine construction."""

    address: int
    data: bytes
