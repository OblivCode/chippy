"""Configuration for constructing a hardware-based emulated machine."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from .memory import MemoryInitialisation

if TYPE_CHECKING:
    from chip.bus.base import MemoryBus
    from chip.processors.base import Processor


@dataclass(frozen=True)
class Profile:
    """Describe a machine's hardware and program-loading configuration.

    The profile holds classes, memory capacities and initial signal values,
    not live component instances. Each Machine will construct its own
    hardware and signals. Treat the configuration dictionaries as read-only.
    The bus class is responsible for physical address decoding.
    """

    name: str
    clock_frequency: int  # Master clock pulses per second.

    processor: type[Processor]
    bus: type[MemoryBus]

    # Physical memory capacities in bytes, keyed by component name.
    ram: dict[str, int]
    rom: dict[str, int]

    # Named logical signal lines and their initial assertion states.
    signals: dict[str, bool]

    # Hardware types, not instances. Wiring and scheduling are separate.
    controllers: dict[str, type]
    peripherals: dict[str, type]

    # Program-loading policy, expressed as a local RAM offset.
    program_memory: str
    program_load_address: int

    # Memory images to preload into writable RAM before running the machine.
    memory_initialisations: tuple[MemoryInitialisation, ...] = ()
