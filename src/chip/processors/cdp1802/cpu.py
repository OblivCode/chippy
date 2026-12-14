"""Initial CDP1802 machine-cycle implementation.

Reference: Intersil CDP1802A/AC/BC datasheet, reset and run-mode state
transitions, instruction summary, and interrupt/DMA descriptions.
https://electrickery.hosting.philpem.me.uk/comp/comx35/doc/cdp1802data.pdf

The documented CDP1802 instruction set is represented. Requests are
sampled at machine-cycle boundaries; sub-cycle electrical timing is not
simulated, and hardware accuracy still needs independent verification.
"""

from enum import Enum, auto

from chip.bus.cdp1802 import CDP1802Bus
from chip.models.integers import UInt4, UInt8, UInt16
from chip.processors.base import Processor
from chip.signals import Signal

from .instructions import Instruction, OPCODE_TABLE


class Phase(Enum):
    """Internal execution phases; initialization uses hardware state S1."""

    INITIALIZE = auto()
    FETCH = auto()
    EXECUTE = auto()
    DMA = auto()
    INTERRUPT = auto()


class Mode(Enum):
    """Operating modes selected by the CLEAR and WAIT input pins."""

    RESET = auto()
    RUN = auto()
    PAUSE = auto()
    LOAD = auto()


class CDP1802(Processor):
    """Reusable CDP1802 CPU, independent of any particular machine."""

    def __init__(self, bus: CDP1802Bus, signals: dict[str, Signal]) -> None:
        """Connect the CPU to its bus and shared logical signal lines.

        The caller creates the signals and wires them to other hardware.
        Keep references to the required lines, not copies of their states.
        """
        self.bus = bus
        self._signals: dict[str, Signal] = {}
        for name in ("interrupt", "dma_in", "dma_out", "ef1", "ef2", "ef3", "ef4", "q"):
            self._signals[name] = signals[name]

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

        # Temporary branch state persists between the two execute stages.
        # This models the required intermediate values, not every ALU latch.
        self.branch_high = UInt8()
        self.branch_taken = False
        self._instruction: Instruction | None = None
        self._executing = False
        self._initialize_pending = True
        self.idle = False
        self.mode = Mode.RUN
        self._stage_index = 0

        # DMA request lines are separate from the transferred data byte.
        # Data transfer remains cycle-based until peripheral wiring is added.
        self._dma_input = 0

        # Output is available only after a DMA-output cycle.
        self.dma_output: int | None = None
        # Byte driven by RAM during an IDL cycle, if any.
        self.idle_output: int | None = None

        # Count elapsed native clock pulses, including the reset exception.
        self.clock_cycles = 0
        self.phase = Phase.INITIALIZE
        self._interrupt_eligible = False
        self.reset()

    @property
    def program_counter(self) -> int:
        """R(P) is the active program counter, not a separate register."""
        return self.r[self.p.value].value

    @property
    def q(self) -> bool:
        """Read the state of the CPU's programmable Q output."""
        return self._signals["q"].read()

    @q.setter
    def q(self, state: bool) -> None:
        """Drive Q when an instruction or CPU reset changes the output."""
        self._signals["q"].write(state)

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
        self.branch_taken = False
        self._executing = False
        self._initialize_pending = True
        self.idle = False
        self.idle_output = None
        self.mode = Mode.RUN

    def set_mode(self, mode: Mode) -> None:
        """Select a control mode at a machine-cycle boundary.

        RESET holds the CPU until RUN or LOAD. PAUSE preserves an
        unfinished instruction. LOAD is entered from RESET and accepts
        DMA input without fetching instructions; leave it through RESET.
        The interface models legal mode changes, not pin transition timing.
        """
        if mode is self.mode:
            return
        if mode is Mode.RESET:
            self.reset()
            self.mode = Mode.RESET
        elif mode is Mode.LOAD:
            if self.mode is not Mode.RESET:
                raise ValueError("Enter LOAD from RESET")
            self.mode = Mode.LOAD
        elif self.mode is Mode.LOAD:
            raise ValueError("Leave LOAD through RESET")
        elif mode is Mode.PAUSE and self.mode is not Mode.RUN:
            raise ValueError("Enter PAUSE from RUN")
        else:
            self.mode = mode

    def set_external_flag(self, number: int, asserted: bool) -> None:
        """Drive an EF input for manual use; True represents a low pin.

        Connected peripherals can instead drive the same shared signal.
        """
        if not 1 <= number <= 4:
            raise ValueError("External flag number must be 1 through 4")
        self._signals[f"ef{number}"].write(asserted)

    def external_flag(self, number: int) -> bool:
        """Return the logical value of an external flag."""
        if not 1 <= number <= 4:
            raise ValueError("External flag number must be 1 through 4")
        return self._signals[f"ef{number}"].read()

    def set_interrupt(self, asserted: bool) -> None:
        """Set the logical interrupt request level."""
        self._signals["interrupt"].write(asserted)

    def set_dma_in(self, asserted: bool, value: int = 0) -> None:
        """Set DMA input request and the byte currently offered by hardware."""
        if not 0 <= value <= 0xFF:
            raise ValueError("DMA input must be an 8-bit byte")
        self._dma_input = value
        self._signals["dma_in"].write(asserted)

    def set_dma_out(self, asserted: bool) -> None:
        """Set the logical DMA output request level."""
        self._signals["dma_out"].write(asserted)

    def step_cycle(self) -> None:
        """Advance the virtual clock by one cycle-sized interval.

        Phase records the cycle just performed. A paused or held-reset
        processor consumes elapsed clock time without executing a cycle.
        Requests are sampled at the boundary, after mandatory stages.
        """
        self.dma_output = None
        self.idle_output = None

        if self.mode in (Mode.RESET, Mode.PAUSE):
            self.clock_cycles += 8
            return

        if self._initialize_pending:
            self.phase = Phase.INITIALIZE
            self._initialize()
            self._initialize_pending = False
            self.clock_cycles += 9
            return

        if self.mode is Mode.LOAD:
            # Front-panel loading accepts successive bytes without running code.
            if self._signals["dma_in"].read():
                self.phase = Phase.DMA
                self._dma_in()
            else:
                self.phase = Phase.EXECUTE
            self.clock_cycles += 8
            return

        if self._executing:
            self.phase = Phase.EXECUTE
            self._execute()
        elif self._signals["dma_in"].read():
            self.phase = Phase.DMA
            self._dma_in()
            self.idle = False
            self._interrupt_eligible = True
        elif self._signals["dma_out"].read():
            self.phase = Phase.DMA
            self._dma_out()
            self.idle = False
            self._interrupt_eligible = True
        elif self._interrupt_eligible and self.ie and self._signals["interrupt"].read():
            self.phase = Phase.INTERRUPT
            self._acknowledge_interrupt()
            self.idle = False
        elif self.idle:
            self.phase = Phase.EXECUTE
            self._idle_cycle()
        else:
            self.phase = Phase.FETCH
            self._fetch()

        self.clock_cycles += 8

    def _idle_cycle(self) -> None:
        """S1 while idle: expose M(R0) without advancing any register."""
        self.idle_output = self.bus.read(self.r[0].value)

    def _initialize(self) -> None:
        """Complete the nine-clock initialization cycle (S1)."""
        self.x.value = 0
        self.p.value = 0
        self.r[0].value = 0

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
        self._executing = True

    def _execute(self) -> None:
        """Perform exactly one stage of the decoded instruction (S1).

        Multi-cycle instructions retain their intermediate state until the
        next cycle. A completed instruction permits external requests
        before the next fetch; forced execute stages take priority.
        """
        instruction = self._instruction
        if instruction is None:
            opcode = (self.i.value << 4) | self.n.value
            raise ValueError(f"Undefined CDP1802 opcode 0x{opcode:02X}")

        instruction.stages[self._stage_index](self)
        self._stage_index += 1

        if self._stage_index == len(instruction.stages):
            self._instruction = None
            self._stage_index = 0
            self._executing = False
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
