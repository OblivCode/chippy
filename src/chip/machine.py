"""Construction and coordination of the original COSMAC VIP.

Reference: RCA COSMAC VIP Instruction Manual (1978), sections II and V
and appendix C (memory map).
https://bitsavers.trailing-edge.com/components/rca/cosmac/COSMAC_VIP_Instruction_Manual_1978.pdf

The machine is independent of host graphics, audio and input libraries.
Video timing, cassette and sound generation are not yet implemented.
"""

from operator import index
from pathlib import Path

from chip.bus.cosmac_vip import CosmacVIPBus
from chip.memory import RAM, ROM
from chip.processors.cdp1802 import CDP1802


class CosmacVIPMachine:
    """Compose the physical components of a 4 KB VIP running CHIP-8.

    The caller supplies original monitor and interpreter bytes. Programs
    are preloaded into RAM as a convenience instead of simulating a tape
    or manual keypad entry. Startup itself remains the monitor's job.
    """

    RAM_SIZE = 0x1000
    FIRMWARE_SIZE = 0x200
    PROGRAM_ADDRESS = 0x200

    def __init__(self, monitor: bytes, interpreter: bytes, program: bytes) -> None:
        """Build the machine and initialize it with the selected program."""
        self.rom = ROM(monitor)
        if self.rom.size != self.FIRMWARE_SIZE:
            raise ValueError("VIP monitor firmware must be 512 bytes")

        if not isinstance(interpreter, (bytes, bytearray, memoryview)):
            raise TypeError("Interpreter must be bytes-like")
        self._interpreter = bytes(interpreter)
        if len(self._interpreter) != self.FIRMWARE_SIZE:
            raise ValueError("VIP CHIP-8 interpreter must be 512 bytes")

        self.ram = RAM(self.RAM_SIZE)
        self.bus = CosmacVIPBus(self.ram, self.rom)
        # The host supplies key states; the VIP hardware selects one key.
        self._pressed_keys: set[int] = set()
        self.load_program(program)

    @classmethod
    def from_files(
        cls,
        monitor_path: str | Path,
        interpreter_path: str | Path,
        program_path: str | Path,
    ) -> "CosmacVIPMachine":
        """Read user-supplied files; no proprietary firmware is bundled."""
        return cls(
            monitor=Path(monitor_path).read_bytes(),
            interpreter=Path(interpreter_path).read_bytes(),
            program=Path(program_path).read_bytes(),
        )

    @property
    def clock_cycles(self) -> int:
        """Elapsed native clock pulses since the last full machine reset.

        The CPU counts eight pulses per normal cycle and nine for its
        initialization cycle. No host-time sleeps or pacing occur here.
        """
        return self.cpu.clock_cycles

    def load_program(self, program: bytes) -> None:
        """Select a new CHIP-8 program and perform a full machine reset.

        The physical RAM capacity is the limit here. On a 4 KB VIP the
        interpreter reserves 0x0EA0 onward for workspace and display data;
        ordinary programs should end before that area. We do not add
        artificial write protection to any of RAM.
        """
        if not isinstance(program, (bytes, bytearray, memoryview)):
            raise TypeError("Program must be bytes-like")
        data = bytes(program)
        if not data:
            raise ValueError("Program must not be empty")
        if len(data) > self.RAM_SIZE - self.PROGRAM_ADDRESS:
            raise ValueError("Program exceeds available physical RAM")

        # Keep an immutable source copy so a full reset can undo changes
        # made by self-modifying code during emulation.
        self._program = data
        self.reset()

    def reset(self) -> None:
        """Reinitialize the whole emulated machine and reload its program.

        This is a deterministic emulator restart, not the original RUN
        switch's reset behaviour, which preserves RAM. The RAM, ROM and
        bus objects are retained; a fresh CPU starts a new clock timeline.
        """
        self.ram.clear()
        # Preload physical RAM directly: the bus hides RAM behind ROM
        # during startup, exactly when these bytes must already be present.
        self.ram.load(0, self._interpreter)
        self.ram.load(self.PROGRAM_ADDRESS, self._program)
        self.bus.reset()
        self.bus.parallel_input = 0xFF
        self._pressed_keys.clear()
        self.cpu = CDP1802(self.bus)

    def set_key(self, key: int, pressed: bool) -> None:
        """Change one of the sixteen hexadecimal keypad key states."""
        key = index(key)
        if not 0 <= key <= 0xF:
            raise ValueError("VIP key must be in the range 0 through 15")
        if pressed:
            self._pressed_keys.add(key)
        else:
            self._pressed_keys.discard(key)

    def step_cycle(self) -> None:
        """Advance the machine by one CPU machine cycle, synchronously.

        OUT 2 selects a keypad line on the bus. EF3 is asserted when the
        selected key is pressed. Sample that signal before CPU execution.

        The future CDP1861 will also supply EF1, interrupt and DMA requests
        and consume the CPU's DMA output. No fake timer ticks or video
        interrupts are generated in its absence.
        """
        self.cpu.set_external_flag(3, self.bus.selected_key in self._pressed_keys)
        self.cpu.step_cycle()
