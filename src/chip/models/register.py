from dataclasses import dataclass, field


@dataclass(frozen=True)
class Register:
    """Immutable specification of a named register in a profile."""
    name: str
    bit_width: int
    # None means the profile does not specify an initial value.
    initial_value: int | None = field(default=None, kw_only=True)

@dataclass(frozen=True)
class MemoryRegister(Register):
    """Immutable specification of a named register that is memory-mapped."""
    address: int