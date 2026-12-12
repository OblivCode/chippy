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
    register = cpu.registers.r[cpu.registers.n.value]
    register.value += 1


def decrement(cpu: "CDP1802") -> None:
    """DEC: subtract one from R(N), wrapping below zero."""
    register = cpu.registers.r[cpu.registers.n.value]
    register.value -= 1


def load_advance(cpu: "CDP1802") -> None:
    """LDA: load D from memory at R(N), then increment that pointer."""
    register = cpu.registers.r[cpu.registers.n.value]
    cpu.registers.d.value = cpu.bus.read(register.value)
    register.value += 1


def store(cpu: "CDP1802") -> None:
    """STR: write the accumulator to the memory address in R(N)."""
    address = cpu.registers.r[cpu.registers.n.value].value
    cpu.bus.write(address, cpu.registers.d.value)


def get_low(cpu: "CDP1802") -> None:
    """GLO: copy the low eight bits of R(N) into the accumulator."""
    cpu.registers.d.value = cpu.registers.r[cpu.registers.n.value].value


def get_high(cpu: "CDP1802") -> None:
    """GHI: copy the high eight bits of R(N) into the accumulator."""
    cpu.registers.d.value = cpu.registers.r[cpu.registers.n.value].value >> 8


def select_program_counter(cpu: "CDP1802") -> None:
    """SEP: select R(N) as the program counter for subsequent fetches."""
    cpu.registers.p.value = cpu.registers.n.value


def select_memory_pointer(cpu: "CDP1802") -> None:
    """SEX: select R(N) as the pointer for X-addressed instructions."""
    cpu.registers.x.value = cpu.registers.n.value


def long_branch_high(cpu: "CDP1802") -> None:
    """LBR, first S1: read the upper byte of the target address."""
    pointer = cpu.registers.r[cpu.registers.p.value]
    cpu.branch_high.value = cpu.bus.read(pointer.value)
    pointer.value += 1


def long_branch_low(cpu: "CDP1802") -> None:
    """LBR, second S1: read the lower byte and replace the program counter."""
    pointer = cpu.registers.r[cpu.registers.p.value]
    low = cpu.bus.read(pointer.value)
    pointer.value = (cpu.branch_high.value << 8) | low


# One definition can describe an entire family of register instructions.
INSTRUCTIONS = (
    Instruction("INC", 0xF0, 0x10, (increment,)),
    Instruction("DEC", 0xF0, 0x20, (decrement,)),
    Instruction("LDA", 0xF0, 0x40, (load_advance,)),
    Instruction("STR", 0xF0, 0x50, (store,)),
    Instruction("GLO", 0xF0, 0x80, (get_low,)),
    Instruction("GHI", 0xF0, 0x90, (get_high,)),
    Instruction("LBR", 0xFF, 0xC0, (long_branch_high, long_branch_low)),
    Instruction("SEP", 0xF0, 0xD0, (select_program_counter,)),
    Instruction("SEX", 0xF0, 0xE0, (select_memory_pointer,)),
)


def build_instruction_table(
    instructions: tuple[Instruction, ...],
) -> tuple[Instruction | None, ...]:
    """Expand opcode patterns into a lookup table indexed by an 8-bit byte.

    Reject ambiguous or invalid definitions rather than letting one
    instruction silently overwrite another. Missing entries remain None
    until their handlers are implemented.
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
