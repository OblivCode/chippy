"""Programmer-visible register storage for the RCA CDP1802."""

from chip.models.integers import UInt4, UInt8, UInt16


class Registers:
    """Hold the CPU's registers without performing instruction execution.

    Each fixed-width value wraps when written. The sixteen R registers
    are distinct objects; P and X select entries in the same register bank.
    Initial zeros are an emulator convention, not a hardware reset promise.
    """

    def __init__(self) -> None:
        """Allocate the register bank, selectors, accumulator and flags."""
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
