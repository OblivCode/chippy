"""Initial CDP1802 machine-cycle implementation.

Reference: Intersil CDP1802A/AC/BC datasheet, reset and run-mode state
transitions, instruction summary, and interrupt/DMA descriptions.
https://electrickery.hosting.philpem.me.uk/comp/comx35/doc/cdp1802data.pdf

Native instruction execution, exact request sampling, IDL and external
control modes are not yet implemented.
"""

from enum import Enum, auto

from chip.bus import MemoryBus
from chip.processors.base import Processor

from .registers import Registers


class Phase(Enum):
    """Internal execution phases; initialization uses hardware state S1."""

    INITIALIZE = auto()
    FETCH = auto()
    EXECUTE = auto()


class CDP1802(Processor):
    """Reusable CDP1802 CPU, independent of any particular machine."""

    def __init__(self, bus: MemoryBus) -> None:
        """Connect the CPU to a memory bus and initialize its internal state."""
        self.bus = bus
        self.registers = Registers()

        # Logical external signal levels (True means asserted).
        self._interrupt_requested = False
        self._dma_in_requested = False
        self._dma_out_requested = False
        self._dma_input = 0

        # Output is available only after a DMA-output cycle.
        self.dma_output: int | None = None

        # Count elapsed native clock pulses, including the reset exception.
        self.clock_cycles = 0
        self.phase = Phase.INITIALIZE
        self._interrupt_eligible = False
        self.reset()

    @property
    def program_counter(self) -> int:
        """R(P) is the active program counter, not a separate register."""
        return self.registers.r[self.registers.p.value].value

    def reset(self) -> None:
        """Begin reset, then initialize X, P and R0 on the next cycle.

        Other registers are not reset by hardware. Zero values for those
        registers at construction are a deterministic power-on convention.
        External input levels and elapsed time survive a CPU reset.
        """
        self.registers.i.value = 0
        self.registers.n.value = 0
        self.registers.q = False
        self.registers.ie = True
        self.phase = Phase.INITIALIZE
        self._interrupt_eligible = False
        self.dma_output = None

    def set_interrupt(self, asserted: bool) -> None:
        """Set the logical interrupt request level."""
        self._interrupt_requested = asserted

    def set_dma_in(self, asserted: bool, value: int = 0) -> None:
        """Set DMA input request and the byte currently offered by hardware."""
        if not 0 <= value <= 0xFF:
            raise ValueError("DMA input must be an 8-bit byte")
        self._dma_in_requested = asserted
        self._dma_input = value

    def set_dma_out(self, asserted: bool) -> None:
        """Set the logical DMA output request level."""
        self._dma_out_requested = asserted

    def step_cycle(self) -> None:
        """Advance one native machine cycle, or fail on unfinished execution.

        This initial implementation handles initialization, fetch and DMA
        at fetch boundaries. Exact interrupt sampling and return-to-fetch
        transitions depend on the forthcoming instruction implementation.
        """
        self.dma_output = None

        if self.phase is Phase.INITIALIZE:
            self._initialize()
            self.clock_cycles += 9
            return

        if self.phase is Phase.FETCH:
            # Service requests in priority order at an eligible boundary.
            if self._dma_in_requested:
                self._dma_in()
            elif self._dma_out_requested:
                self._dma_out()
            elif self._interrupt_eligible and self.registers.ie and self._interrupt_requested:
                self._acknowledge_interrupt()
            else:
                self._fetch()
        else:
            self._execute()

        self.clock_cycles += 8

    def _initialize(self) -> None:
        """Complete the nine-clock initialization cycle (S1)."""
        self.registers.x.value = 0
        self.registers.p.value = 0
        self.registers.r[0].value = 0
        self.phase = Phase.FETCH

    def _fetch(self) -> None:
        """Fetch the native opcode from R(P), increment R(P), and decode I/N."""
        address = self.program_counter
        opcode = self.bus.read(address)
        self.registers.r[self.registers.p.value].value = address + 1
        self.registers.i.value = opcode >> 4
        self.registers.n.value = opcode & 0xF
        self.phase = Phase.EXECUTE

    def _execute(self) -> None:
        """S1 execution will be implemented instruction family by family."""
        opcode = (self.registers.i.value << 4) | self.registers.n.value
        raise NotImplementedError(f"CDP1802 opcode 0x{opcode:02X} not implemented")

    def _dma_in(self) -> None:
        """S2: transfer the external byte into M(R0), then increment R0."""
        address = self.registers.r[0].value
        self.bus.write(address, self._dma_input)
        self.registers.r[0].value = address + 1

    def _dma_out(self) -> None:
        """S2: transfer M(R0) to the requesting device, then increment R0."""
        address = self.registers.r[0].value
        self.dma_output = self.bus.read(address)
        self.registers.r[0].value = address + 1

    def _acknowledge_interrupt(self) -> None:
        """S3: save selectors, switch to R1, and disable interrupts."""
        self.registers.t.value = (self.registers.x.value << 4) | self.registers.p.value
        self.registers.x.value = 2
        self.registers.p.value = 1
        self.registers.ie = False
        self._interrupt_eligible = False
