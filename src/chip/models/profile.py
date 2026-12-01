from dataclasses import dataclass

from .instruction_set import InstructionSet
from .memory import MemoryRegion, MemoryInitialisation
from .register import Register

@dataclass(frozen=True)
class Profile:
    """Immutable specifications defining a target machine."""

    name: str
    instruction_set: InstructionSet
    timer_frequency_hz: float
    display_refresh_rate_hz: float

    registers: tuple[Register, ...]

    program_load_address: int
    entry_point_address: int

    memory_regions: tuple[MemoryRegion, ...]
    memory_initialisations: tuple[MemoryInitialisation, ...]

    keypads: tuple[int, ...]
    # Keys per keypad: (16,) is one keypad; (8, 8) is two eight-key keypads.

    display_resolution: tuple[int, int]
    display_bit_depth: int
    display_plane_count: int
