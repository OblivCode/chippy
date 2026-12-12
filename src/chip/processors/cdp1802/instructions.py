"""Native CDP1802 instruction definitions and execution stages.

Each stage performs the work of one S1 (execute) machine cycle. The CPU
handles S0 (fetch), clock accounting and external requests separately.

Reference: RCA CDP1802 User Manual, instruction repertoire and timing
diagrams; Intersil CDP1802AC/3 datasheet, instruction summary.
https://www.renesas.com/en/document/dst/cdp1802ac3-datasheet
"""

from dataclasses import dataclass
from typing import TYPE_CHECKING, Callable

if TYPE_CHECKING:
    from .cpu import CDP1802


Stage = Callable[["CDP1802"], None]


@dataclass(frozen=True)
class Instruction:
    """Describe an opcode pattern and its ordered execution cycles.

    A mask selects the significant bits of a fetched opcode. For example,
    mask 0xF0 and opcode 0x10 match all sixteen INC instructions; the
    remaining bits select the register. A mask of 0xFF matches one byte.
    """

    mnemonic: str
    mask: int
    opcode: int
    stages: tuple[Stage, ...]

    def matches(self, opcode: int) -> bool:
        """Return whether the fetched byte belongs to this instruction."""
        return (opcode & self.mask) == self.opcode

    @property
    def machine_cycles(self) -> int:
        """Describe the normal duration: one fetch plus all execute stages.

        This is derived metadata, not a separate timing mechanism.
        DMA, interrupts and idle time are handled by the CPU.
        """
        return 1 + len(self.stages)


def increment(cpu: "CDP1802") -> None:
    """INC: add one to R(N), wrapping at the register's 16-bit limit."""
    register = cpu.r[cpu.n.value]
    register.value += 1


def decrement(cpu: "CDP1802") -> None:
    """DEC: subtract one from R(N), wrapping below zero."""
    register = cpu.r[cpu.n.value]
    register.value -= 1


def load_advance(cpu: "CDP1802") -> None:
    """LDA: load D from memory at R(N), then increment that pointer."""
    register = cpu.r[cpu.n.value]
    cpu.d.value = cpu.bus.read(register.value)
    register.value += 1


def store(cpu: "CDP1802") -> None:
    """STR: write the accumulator to the memory address in R(N)."""
    address = cpu.r[cpu.n.value].value
    cpu.bus.write(address, cpu.d.value)


def get_low(cpu: "CDP1802") -> None:
    """GLO: copy the low eight bits of R(N) into the accumulator."""
    cpu.d.value = cpu.r[cpu.n.value].value


def get_high(cpu: "CDP1802") -> None:
    """GHI: copy the high eight bits of R(N) into the accumulator."""
    cpu.d.value = cpu.r[cpu.n.value].value >> 8


def select_program_counter(cpu: "CDP1802") -> None:
    """SEP: select R(N) as the program counter for subsequent fetches."""
    cpu.p.value = cpu.n.value


def select_memory_pointer(cpu: "CDP1802") -> None:
    """SEX: select R(N) as the pointer for X-addressed instructions."""
    cpu.x.value = cpu.n.value


def _branch_condition(cpu: "CDP1802") -> bool:
    """Decode the condition shared by short and long branch instructions.

    N's low three bits select the condition; its high bit negates it.
    The external flags are logical assertions, not raw pin voltages.
    """
    selector = cpu.n.value & 7
    if selector == 0:
        condition = True
    elif selector == 1:
        condition = cpu.q
    elif selector == 2:
        condition = cpu.d.value == 0
    elif selector == 3:
        condition = cpu.df
    else:
        condition = cpu.external_flag(selector - 3)

    if cpu.n.value & 8:
        return not condition
    return condition


def short_branch(cpu: "CDP1802") -> None:
    """Replace the low byte of R(P) if the branch condition is true.

    Keep the page of the operand address, not the address of the opcode.
    A failed branch (including SKP) advances past the operand.
    """
    pointer = cpu.r[cpu.p.value]
    if _branch_condition(cpu):
        target = cpu.bus.read(pointer.value)
        pointer.value = (pointer.value & 0xFF00) | target
    else:
        pointer.value += 1


def long_branch_high(cpu: "CDP1802") -> None:
    """First S1: decide the branch and retain the target's high byte."""
    pointer = cpu.r[cpu.p.value]
    cpu.branch_taken = _branch_condition(cpu)
    if cpu.branch_taken:
        cpu.branch_high.value = cpu.bus.read(pointer.value)
    pointer.value += 1


def long_branch_low(cpu: "CDP1802") -> None:
    """Second S1: finish a taken branch or advance past its last operand."""
    pointer = cpu.r[cpu.p.value]
    if cpu.branch_taken:
        low = cpu.bus.read(pointer.value)
        pointer.value = (cpu.branch_high.value << 8) | low
    else:
        pointer.value += 1


def long_skip_first(cpu: "CDP1802") -> None:
    """First S1: decide whether the next two bytes should be skipped."""
    selector = cpu.n.value
    if selector == 5:      # LSNQ
        cpu.branch_taken = not cpu.q
    elif selector == 6:    # LSNZ
        cpu.branch_taken = cpu.d.value != 0
    elif selector == 7:    # LSNF
        cpu.branch_taken = not cpu.df
    elif selector == 8:    # LSKP
        cpu.branch_taken = True
    elif selector == 12:   # LSIE
        cpu.branch_taken = cpu.ie
    elif selector == 13:   # LSQ
        cpu.branch_taken = cpu.q
    elif selector == 14:   # LSZ
        cpu.branch_taken = cpu.d.value == 0
    else:                  # LSDF (selector 15)
        cpu.branch_taken = cpu.df

    if cpu.branch_taken:
        cpu.r[cpu.p.value].value += 1


def long_skip_second(cpu: "CDP1802") -> None:
    """Second S1: skip the second byte if the condition was true."""
    if cpu.branch_taken:
        cpu.r[cpu.p.value].value += 1


def no_operation(cpu: "CDP1802") -> None:
    """NOP: occupy an execution cycle without changing the registers."""
    # C4 needs two S1 cycles, even though neither changes CPU state.
    pass


def idle(cpu: "CDP1802") -> None:
    """IDL: expose M(R0) and wait in S1 for DMA or an enabled interrupt."""
    cpu.idle = True
    cpu._idle_cycle()


def read_immediate(cpu: "CDP1802") -> int:
    """Read the operand following the opcode and advance the active PC."""
    pointer = cpu.r[cpu.p.value]
    value = cpu.bus.read(pointer.value)
    pointer.value += 1
    return value


def read_via_x(cpu: "CDP1802") -> int:
    """Read a byte at R(X) without changing the pointer."""
    return cpu.bus.read(cpu.r[cpu.x.value].value)


def load_via_n(cpu: "CDP1802") -> None:
    """LDN: load D from the address in R(N); N=0 belongs to IDL."""
    cpu.d.value = cpu.bus.read(cpu.r[cpu.n.value].value)


def load_via_x(cpu: "CDP1802") -> None:
    """LDX: load the accumulator from memory at R(X)."""
    cpu.d.value = read_via_x(cpu)


def load_x_advance(cpu: "CDP1802") -> None:
    """LDXA: load D from R(X) and advance that pointer."""
    pointer = cpu.r[cpu.x.value]
    cpu.d.value = cpu.bus.read(pointer.value)
    pointer.value += 1


def load_immediate(cpu: "CDP1802") -> None:
    """LDI: load the byte following the opcode into D."""
    cpu.d.value = read_immediate(cpu)


def store_x_decrement(cpu: "CDP1802") -> None:
    """STXD: store D at R(X), then move the pointer back one byte."""
    pointer = cpu.r[cpu.x.value]
    cpu.bus.write(pointer.value, cpu.d.value)
    pointer.value -= 1


def increment_x(cpu: "CDP1802") -> None:
    """IRX: increment the register selected by X."""
    cpu.r[cpu.x.value].value += 1


def put_low(cpu: "CDP1802") -> None:
    """PLO: replace the low byte of R(N), preserving its high byte."""
    register = cpu.r[cpu.n.value]
    register.value = (register.value & 0xFF00) | cpu.d.value


def put_high(cpu: "CDP1802") -> None:
    """PHI: replace the high byte of R(N), preserving its low byte."""
    register = cpu.r[cpu.n.value]
    register.value = (register.value & 0xFF) | (cpu.d.value << 8)


def output_port(cpu: "CDP1802") -> None:
    """OUT: send M(R(X)) to port N, then advance R(X)."""
    pointer = cpu.r[cpu.x.value]
    value = cpu.bus.read(pointer.value)
    cpu.bus.output(cpu.n.value, value)
    pointer.value += 1


def input_port(cpu: "CDP1802") -> None:
    """INP: copy the port byte to D and M(R(X)); do not advance R(X)."""
    value = cpu.bus.input(cpu.n.value & 7)
    cpu.bus.write(cpu.r[cpu.x.value].value, value)
    cpu.d.value = value


def _add(cpu: "CDP1802", operand: int, carry: int = 0) -> None:
    """Add using an unrestricted integer so the ninth bit is not lost."""
    result = cpu.d.value + operand + carry
    cpu.df = result > 0xFF
    cpu.d.value = result


def _subtract(cpu: "CDP1802", left: int, right: int, borrow: int = 0) -> None:
    """Subtract, setting DF for no borrow; D keeps the low eight bits."""
    result = left - right - borrow
    cpu.df = result >= 0
    cpu.d.value = result


def bitwise_or(cpu: "CDP1802") -> None:
    """OR: combine D and memory using inclusive OR."""
    cpu.d.value |= read_via_x(cpu)


def or_immediate(cpu: "CDP1802") -> None:
    """ORI: combine D and the immediate byte using OR."""
    cpu.d.value |= read_immediate(cpu)


def bitwise_and(cpu: "CDP1802") -> None:
    """AND: retain bits set in both D and memory."""
    cpu.d.value &= read_via_x(cpu)


def and_immediate(cpu: "CDP1802") -> None:
    """ANI: retain bits set in both D and the immediate byte."""
    cpu.d.value &= read_immediate(cpu)


def bitwise_xor(cpu: "CDP1802") -> None:
    """XOR: retain bits that differ between D and memory."""
    cpu.d.value ^= read_via_x(cpu)


def xor_immediate(cpu: "CDP1802") -> None:
    """XRI: retain bits that differ between D and the immediate byte."""
    cpu.d.value ^= read_immediate(cpu)


def add(cpu: "CDP1802") -> None:
    """ADD: add memory to D, updating carry."""
    _add(cpu, read_via_x(cpu))


def add_immediate(cpu: "CDP1802") -> None:
    """ADI: add the immediate byte to D."""
    _add(cpu, read_immediate(cpu))


def add_with_carry(cpu: "CDP1802") -> None:
    """ADC: add memory and the incoming carry to D."""
    _add(cpu, read_via_x(cpu), int(cpu.df))


def add_immediate_with_carry(cpu: "CDP1802") -> None:
    """ADCI: add the immediate byte and incoming carry to D."""
    _add(cpu, read_immediate(cpu), int(cpu.df))


def subtract_d(cpu: "CDP1802") -> None:
    """SD: subtract D from the memory byte."""
    _subtract(cpu, read_via_x(cpu), cpu.d.value)


def subtract_d_immediate(cpu: "CDP1802") -> None:
    """SDI: subtract D from the immediate byte."""
    _subtract(cpu, read_immediate(cpu), cpu.d.value)


def subtract_d_with_borrow(cpu: "CDP1802") -> None:
    """SDB: subtract D and the incoming borrow from memory."""
    _subtract(cpu, read_via_x(cpu), cpu.d.value, int(not cpu.df))


def subtract_d_immediate_with_borrow(cpu: "CDP1802") -> None:
    """SDBI: subtract D and the incoming borrow from the immediate byte."""
    _subtract(cpu, read_immediate(cpu), cpu.d.value, int(not cpu.df))


def subtract_memory(cpu: "CDP1802") -> None:
    """SM: subtract the memory byte from D."""
    _subtract(cpu, cpu.d.value, read_via_x(cpu))


def subtract_memory_immediate(cpu: "CDP1802") -> None:
    """SMI: subtract the immediate byte from D."""
    _subtract(cpu, cpu.d.value, read_immediate(cpu))


def subtract_memory_with_borrow(cpu: "CDP1802") -> None:
    """SMB: subtract memory and the incoming borrow from D."""
    _subtract(cpu, cpu.d.value, read_via_x(cpu), int(not cpu.df))


def subtract_memory_immediate_with_borrow(cpu: "CDP1802") -> None:
    """SMBI: subtract the immediate byte and incoming borrow from D."""
    _subtract(cpu, cpu.d.value, read_immediate(cpu), int(not cpu.df))


def shift_right(cpu: "CDP1802") -> None:
    """SHR: move D right, copying the outgoing low bit into DF."""
    cpu.df = bool(cpu.d.value & 1)
    cpu.d.value >>= 1


def shift_left(cpu: "CDP1802") -> None:
    """SHL: move D left, copying the outgoing high bit into DF."""
    cpu.df = bool(cpu.d.value & 0x80)
    cpu.d.value <<= 1


def shift_right_with_carry(cpu: "CDP1802") -> None:
    """SHRC: shift right through DF, preserving the old carry first."""
    carry = int(cpu.df)
    cpu.df = bool(cpu.d.value & 1)
    cpu.d.value = (cpu.d.value >> 1) | (carry << 7)


def shift_left_with_carry(cpu: "CDP1802") -> None:
    """SHLC: shift left through DF, preserving the old carry first."""
    carry = int(cpu.df)
    cpu.df = bool(cpu.d.value & 0x80)
    cpu.d.value = (cpu.d.value << 1) | carry


def _restore_selectors(cpu: "CDP1802", enable_interrupts: bool) -> None:
    """Restore P and X from memory and advance the original X pointer."""
    # Keep a reference to the old R(X): X itself is about to change.
    pointer = cpu.r[cpu.x.value]
    selectors = cpu.bus.read(pointer.value)
    pointer.value += 1
    cpu.x.value = selectors >> 4
    cpu.p.value = selectors & 0xF
    cpu.ie = enable_interrupts


def return_from_interrupt(cpu: "CDP1802") -> None:
    """RET: restore the saved selectors and enable interrupts."""
    _restore_selectors(cpu, True)


def disable_interrupts(cpu: "CDP1802") -> None:
    """DIS: restore the saved selectors but leave interrupts disabled."""
    _restore_selectors(cpu, False)


def save_selectors(cpu: "CDP1802") -> None:
    """SAV: store T at R(X) without changing the memory pointer."""
    cpu.bus.write(cpu.r[cpu.x.value].value, cpu.t.value)


def mark(cpu: "CDP1802") -> None:
    """MARK: save X/P in T and on the R2 stack, then set X to P."""
    cpu.t.value = (cpu.x.value << 4) | cpu.p.value
    cpu.bus.write(cpu.r[2].value, cpu.t.value)
    cpu.x.value = cpu.p.value
    cpu.r[2].value -= 1


def reset_q(cpu: "CDP1802") -> None:
    """REQ: clear the programmable Q output signal."""
    cpu.q = False


def set_q(cpu: "CDP1802") -> None:
    """SEQ: assert the programmable Q output signal."""
    cpu.q = True


# One definition can describe an entire family of register instructions.
INSTRUCTIONS = (
    Instruction("IDL", 0xFF, 0x00, (idle,)),
    Instruction("LDN", 0xFF, 0x01, (load_via_n,)),
    Instruction("LDN", 0xFE, 0x02, (load_via_n,)),
    Instruction("LDN", 0xFC, 0x04, (load_via_n,)),
    Instruction("LDN", 0xF8, 0x08, (load_via_n,)),
    Instruction("INC", 0xF0, 0x10, (increment,)),
    Instruction("DEC", 0xF0, 0x20, (decrement,)),
    Instruction("BR", 0xFF, 0x30, (short_branch,)),
    Instruction("BQ", 0xFF, 0x31, (short_branch,)),
    Instruction("BZ", 0xFF, 0x32, (short_branch,)),
    Instruction("BDF", 0xFF, 0x33, (short_branch,)),
    Instruction("B1", 0xFF, 0x34, (short_branch,)),
    Instruction("B2", 0xFF, 0x35, (short_branch,)),
    Instruction("B3", 0xFF, 0x36, (short_branch,)),
    Instruction("B4", 0xFF, 0x37, (short_branch,)),
    Instruction("SKP", 0xFF, 0x38, (short_branch,)),
    Instruction("BNQ", 0xFF, 0x39, (short_branch,)),
    Instruction("BNZ", 0xFF, 0x3A, (short_branch,)),
    Instruction("BNF", 0xFF, 0x3B, (short_branch,)),
    Instruction("BN1", 0xFF, 0x3C, (short_branch,)),
    Instruction("BN2", 0xFF, 0x3D, (short_branch,)),
    Instruction("BN3", 0xFF, 0x3E, (short_branch,)),
    Instruction("BN4", 0xFF, 0x3F, (short_branch,)),
    Instruction("LDA", 0xF0, 0x40, (load_advance,)),
    Instruction("STR", 0xF0, 0x50, (store,)),
    Instruction("IRX", 0xFF, 0x60, (increment_x,)),
    Instruction("OUT", 0xFF, 0x61, (output_port,)),
    Instruction("OUT", 0xFE, 0x62, (output_port,)),
    Instruction("OUT", 0xFC, 0x64, (output_port,)),
    Instruction("INP", 0xFF, 0x69, (input_port,)),
    Instruction("INP", 0xFE, 0x6A, (input_port,)),
    Instruction("INP", 0xFC, 0x6C, (input_port,)),
    Instruction("RET", 0xFF, 0x70, (return_from_interrupt,)),
    Instruction("DIS", 0xFF, 0x71, (disable_interrupts,)),
    Instruction("LDXA", 0xFF, 0x72, (load_x_advance,)),
    Instruction("STXD", 0xFF, 0x73, (store_x_decrement,)),
    Instruction("ADC", 0xFF, 0x74, (add_with_carry,)),
    Instruction("SDB", 0xFF, 0x75, (subtract_d_with_borrow,)),
    Instruction("SHRC", 0xFF, 0x76, (shift_right_with_carry,)),
    Instruction("SMB", 0xFF, 0x77, (subtract_memory_with_borrow,)),
    Instruction("SAV", 0xFF, 0x78, (save_selectors,)),
    Instruction("MARK", 0xFF, 0x79, (mark,)),
    Instruction("REQ", 0xFF, 0x7A, (reset_q,)),
    Instruction("SEQ", 0xFF, 0x7B, (set_q,)),
    Instruction("ADCI", 0xFF, 0x7C, (add_immediate_with_carry,)),
    Instruction("SDBI", 0xFF, 0x7D, (subtract_d_immediate_with_borrow,)),
    Instruction("SHLC", 0xFF, 0x7E, (shift_left_with_carry,)),
    Instruction("SMBI", 0xFF, 0x7F, (subtract_memory_immediate_with_borrow,)),
    Instruction("GLO", 0xF0, 0x80, (get_low,)),
    Instruction("GHI", 0xF0, 0x90, (get_high,)),
    Instruction("PLO", 0xF0, 0xA0, (put_low,)),
    Instruction("PHI", 0xF0, 0xB0, (put_high,)),
    Instruction("LBR", 0xFF, 0xC0, (long_branch_high, long_branch_low)),
    Instruction("LBQ", 0xFF, 0xC1, (long_branch_high, long_branch_low)),
    Instruction("LBZ", 0xFF, 0xC2, (long_branch_high, long_branch_low)),
    Instruction("LBDF", 0xFF, 0xC3, (long_branch_high, long_branch_low)),
    Instruction("NOP", 0xFF, 0xC4, (no_operation, no_operation)),
    Instruction("LSNQ", 0xFF, 0xC5, (long_skip_first, long_skip_second)),
    Instruction("LSNZ", 0xFF, 0xC6, (long_skip_first, long_skip_second)),
    Instruction("LSNF", 0xFF, 0xC7, (long_skip_first, long_skip_second)),
    Instruction("LSKP", 0xFF, 0xC8, (long_skip_first, long_skip_second)),
    Instruction("LBNQ", 0xFF, 0xC9, (long_branch_high, long_branch_low)),
    Instruction("LBNZ", 0xFF, 0xCA, (long_branch_high, long_branch_low)),
    Instruction("LBNF", 0xFF, 0xCB, (long_branch_high, long_branch_low)),
    Instruction("LSIE", 0xFF, 0xCC, (long_skip_first, long_skip_second)),
    Instruction("LSQ", 0xFF, 0xCD, (long_skip_first, long_skip_second)),
    Instruction("LSZ", 0xFF, 0xCE, (long_skip_first, long_skip_second)),
    Instruction("LSDF", 0xFF, 0xCF, (long_skip_first, long_skip_second)),
    Instruction("SEP", 0xF0, 0xD0, (select_program_counter,)),
    Instruction("SEX", 0xF0, 0xE0, (select_memory_pointer,)),
    Instruction("LDX", 0xFF, 0xF0, (load_via_x,)),
    Instruction("OR", 0xFF, 0xF1, (bitwise_or,)),
    Instruction("AND", 0xFF, 0xF2, (bitwise_and,)),
    Instruction("XOR", 0xFF, 0xF3, (bitwise_xor,)),
    Instruction("ADD", 0xFF, 0xF4, (add,)),
    Instruction("SD", 0xFF, 0xF5, (subtract_d,)),
    Instruction("SHR", 0xFF, 0xF6, (shift_right,)),
    Instruction("SM", 0xFF, 0xF7, (subtract_memory,)),
    Instruction("LDI", 0xFF, 0xF8, (load_immediate,)),
    Instruction("ORI", 0xFF, 0xF9, (or_immediate,)),
    Instruction("ANI", 0xFF, 0xFA, (and_immediate,)),
    Instruction("XRI", 0xFF, 0xFB, (xor_immediate,)),
    Instruction("ADI", 0xFF, 0xFC, (add_immediate,)),
    Instruction("SDI", 0xFF, 0xFD, (subtract_d_immediate,)),
    Instruction("SHL", 0xFF, 0xFE, (shift_left,)),
    Instruction("SMI", 0xFF, 0xFF, (subtract_memory_immediate,)),
)


def build_instruction_table(
    instructions: tuple[Instruction, ...],
) -> tuple[Instruction | None, ...]:
    """Expand opcode patterns into a lookup table indexed by an 8-bit byte.

    Reject ambiguous or invalid definitions rather than letting one
    instruction silently overwrite another. The undefined CDP1802 opcode 0x68 remains None; it is not
    silently interpreted as a later 1805/1806 extension.
    """
    table: list[Instruction | None] = [None] * 256
    for instruction in instructions:
        if not 0 <= instruction.mask <= 0xFF:
            raise ValueError("Instruction mask must be an eight-bit value")
        if not 0 <= instruction.opcode <= 0xFF:
            raise ValueError("Instruction opcode must be an eight-bit value")
        if instruction.opcode & instruction.mask != instruction.opcode:
            raise ValueError(f"Opcode does not fit mask: {instruction.mnemonic}")
        if not instruction.stages:
            raise ValueError(f"Missing execution stages: {instruction.mnemonic}")

        for opcode in range(256):
            if instruction.matches(opcode):
                if table[opcode] is not None:
                    raise ValueError(f"Overlapping opcode definitions: 0x{opcode:02X}")
                table[opcode] = instruction

    return tuple(table)


# Decode once at import time, then look up each fetched byte directly.
OPCODE_TABLE = build_instruction_table(INSTRUCTIONS)
