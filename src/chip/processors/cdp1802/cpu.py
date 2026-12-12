"""Initial CDP1802 machine-cycle implementation.

Reference: Intersil CDP1802A/AC/BC datasheet, reset and run-mode state
transitions, instruction summary, and interrupt/DMA descriptions.
https://electrickery.hosting.philpem.me.uk/comp/comx35/doc/cdp1802data.pdf

Instruction coverage is partial. Exact request sampling, IDL, external
control modes and bus pin timing are not yet implemented.
"""

from enum import Enum, auto

from chip.bus import MemoryBus
from chip.models.integers import UInt4, UInt8, UInt16
from chip.processors.base import Processor

from .instructions import Instruction, OPCODE_TABLE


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
        # The CPU owns its registers. Unspecified power-on values start
        # at zero for reproducibility, not because hardware reset clears them.
        self.r = tuple(UInt16() for _ in range(16))

        # P selects the program counter; X selects a memory pointer.
        self.p = UInt4()
        self.x = UInt4()

        # D holds arithmetic data; DF is the carry/no-borrow flag.
        self.d = UInt8()
        self.df = False

        # T saves the X and P selectors when an interrupt is accepted.
        self.t = UInt8()

        # I and N contain the upper and lower halves of the current opcode.
        self.i = UInt4()
        self.n = UInt4()

        # IE enables interrupts; Q is the programmable output signal.
        self.ie = True
        self.q = False

        # Temporary storage for the high address byte between LBR stages.
        # This models the required intermediate value, not every ALU latch.
        self.branch_high = UInt8()
        self._instruction: Instruction | None = None
        self._stage_index = 0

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
        return self.r[self.p.value].value

    def reset(self) -> None:
        """Begin reset, then initialize X, P and R0 on the next cycle.

        Other registers are not reset by hardware. Zero values for those
        registers at construction are a deterministic power-on convention.
        External input levels and elapsed time survive a CPU reset.
        """
        self.i.value = 0
        self.n.value = 0
        self.q = False
        self.ie = True
        self.phase = Phase.INITIALIZE
        self._interrupt_eligible = False
        self.dma_output = None
        self._instruction = None
        self._stage_index = 0
        self.branch_high.value = 0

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

        Fetch and each execute stage occupy a separate cycle. External
        requests are handled at instruction boundaries, not between forced
        execute stages. Pin-level request sampling is still provisional.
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
            elif (
                self._interrupt_eligible
                and self.ie
                and self._interrupt_requested
            ):
                self._acknowledge_interrupt()
            else:
                self._fetch()
        else:
            self._execute()

        self.clock_cycles += 8

    def _initialize(self) -> None:
        """Complete the nine-clock initialization cycle (S1)."""
        self.x.value = 0
        self.p.value = 0
        self.r[0].value = 0
        self.phase = Phase.FETCH

    def _fetch(self) -> None:
        """Fetch the native opcode from R(P), increment R(P), and decode I/N."""
        address = self.program_counter
        opcode = self.bus.read(address)
        self.r[self.p.value].value = address + 1
        self.i.value = opcode >> 4
        self.n.value = opcode & 0xF
        self._instruction = OPCODE_TABLE[opcode]
        self._stage_index = 0
        self._interrupt_eligible = False
        self.phase = Phase.EXECUTE

    def _execute(self) -> None:
        """Perform exactly one stage of the decoded instruction (S1).

        Multi-cycle instructions retain their intermediate state until the
        next cycle. A completed instruction permits external requests
        before the next fetch; forced execute stages take priority.
        """
        instruction = self._instruction
        if instruction is None:
            opcode = (self.i.value << 4) | self.n.value
            raise NotImplementedError(f"CDP1802 opcode 0x{opcode:02X} not implemented")

        instruction.stages[self._stage_index](self)
        self._stage_index += 1

        if self._stage_index == len(instruction.stages):
            self._instruction = None
            self._stage_index = 0
            self.phase = Phase.FETCH
            self._interrupt_eligible = True

    def _dma_in(self) -> None:
        """S2: transfer the external byte into M(R0), then increment R0."""
        address = self.r[0].value
        self.bus.write(address, self._dma_input)
        self.r[0].value = address + 1

    def _dma_out(self) -> None:
        """S2: transfer M(R0) to the requesting device, then increment R0."""
        address = self.r[0].value
        self.dma_output = self.bus.read(address)
        self.r[0].value = address + 1

    def _acknowledge_interrupt(self) -> None:
        """S3: save selectors, switch to R1, and disable interrupts."""
        self.t.value = (self.x.value << 4) | self.p.value
        self.x.value = 2
        self.p.value = 1
        self.ie = False
        self._interrupt_eligible = False
