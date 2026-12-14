"""Generic, profile-configured machine construction and coordination.

Memory and signal construction are implemented. Bus and processor wiring,
peripheral scheduling and reset behaviour are separate development steps.
"""

from chip.memory import RAM, ROM
from chip.models.profile import Profile
from chip.signals import Signal


class Machine:
    """Construct independent hardware state from a profile and firmware."""

    def __init__(self, profile: Profile, firmware: dict[str, bytes]) -> None:
        """Allocate memory and signals, then preload the supplied firmware."""
        self.profile = profile

        # Retain the original firmware for future full machine restarts.
        # Copy mutable byte buffers so external changes cannot alter it.
        self.firmware: dict[str, bytes] = {}
        for name, data in firmware.items():
            if not isinstance(data, (bytes, bytearray, memoryview)):
                raise TypeError(f"Firmware '{name}' must be bytes-like")
            self.firmware[name] = bytes(data)

        self.clock_cycles = 0
        self.ram = self._build_ram()
        self.rom = self._build_rom()
        self.signals = self._build_signals()
        self._initialise_memory()

    def _build_ram(self) -> dict[str, RAM]:
        """Allocate independent RAM components using profile capacities."""
        memory: dict[str, RAM] = {}

        for name, size in self.profile.ram.items():
            memory[name] = RAM(size)

        return memory

    def _build_rom(self) -> dict[str, ROM]:
        """Construct read-only memory from the named firmware images."""
        memory: dict[str, ROM] = {}

        for name, size in self.profile.rom.items():
            if name not in self.firmware:
                raise ValueError(f"Missing firmware: {name}")

            data = self.firmware[name]
            if len(data) != size:
                raise ValueError(
                    f"Firmware '{name}' requires {size} bytes, got {len(data)}"
                )

            memory[name] = ROM(data)

        return memory

    def _build_signals(self) -> dict[str, Signal]:
        """Create fresh hardware signal lines with their initial states."""
        signals: dict[str, Signal] = {}

        for name, initial in self.profile.signals.items():
            signals[name] = Signal(initial)

        return signals

    def _initialise_memory(self) -> None:
        """Preload named firmware images into physical writable memory.

        Addresses are local to each RAM component. Loading directly into
        RAM avoids any startup ROM overlay or other bus address mapping.
        Validate all blocks before writing any of them.
        """
        for block in self.profile.memory_initialisations:
            if block.source not in self.firmware:
                raise ValueError(f"Missing firmware: {block.source}")

            data = self.firmware[block.source]
            if len(data) != block.size:
                raise ValueError(
                    f"Firmware '{block.source}' requires {block.size} bytes, "
                    f"got {len(data)}"
                )

            if block.target not in self.ram:
                raise ValueError(f"Unknown RAM component: {block.target}")

            if block.size <= 0 or not (
                0 <= block.address <= self.ram[block.target].size - block.size
            ):
                raise ValueError(
                    f"Firmware '{block.source}' does not fit RAM '{block.target}'"
                )

        for block in self.profile.memory_initialisations:
            self.ram[block.target].load(
                block.address,
                self.firmware[block.source],
            )
