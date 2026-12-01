"""Original CHIP-8 behaviour profile, based on the COSMAC VIP (4 KB RAM).

Execution pacing is a Machine setting. Host hardware timing is not modelled.

Reference: RCA COSMAC VIP Instruction Manual (1978), printed pp. 21, 33, 35-38, 89.
https://storage.googleapis.com/wzukusers/user-34724694/documents/130d458901764787969269f48aeeee2a/VIP_Manual.pdf
"""

from chip.models import (
    InstructionSet,
    MemoryInitialisation,
    MemoryRegion,
    MemoryRegister,
    Profile,
    Register,
)

# - Identity and timing -

_name = "COSMAC VIP"

# Portable CHIP-8 timing: fixed rates independent of execution speed.
_timer_frequency_hz: float = 60.0
_display_refresh_rate_hz: float = 60.0

# - Display and input -

_keypads: tuple[int, ...] = (16,)
_display_resolution: tuple[int, int] = (64, 32)
_display_bit_depth: int = 1
_display_plane_count: int = 1

# Register specifications

# V0-VF are CHIP-8's 8-bit variables; VF also serves as a flag.
# PC and I correspond to 16-bit RCA 1802 registers R5 and RA on the VIP.
# DISPLAY_PAGE represents RB's upper byte, initially the top 4 KB RAM page.
_registers = (
    # V0-VF occupy the last 16 bytes of the page before display RAM.
    *(MemoryRegister(name=f"V{index:X}", bit_width=8, address=0x0EF0 + index)
      for index in range(16)),
    Register(name="INDEX", bit_width=16),  # Index register (RA)
    # Initialised from entry_point_address, rather than duplicated here.
    Register(name="PROGRAM_COUNTER", bit_width=16),  # Program counter (R5)
    Register(name="DELAY_TIMER", bit_width=8),  # Delay timer (upper byte of R8)
    Register(name="SOUND_TIMER", bit_width=8),  # Sound timer (lower byte of R8)
    Register(name="DISPLAY_PAGE", bit_width=8, initial_value=0x0F),  # Upper byte of RB
)

# Instructions

# TODO: Implement and test VIP instructions, including DXYN drawing into the
# DISPLAY_PAGE RAM, flags, input, sound, and draw waits.
_instruction_set: InstructionSet = InstructionSet()


_program_load_address: int = 0x200
_entry_point_address: int = 0x1FC


# - Initial memory contents -


# TODO: Implement 004B; define support for other native 0NNN calls.
_startup_instructions: bytes = bytes.fromhex("00 E0 00 4B")

# TODO: Load the complete interpreter at 0x0000-0x01FF.
# TODO: Preserve register/stack/workspace RAM layout (manual p. 36).

# Manual p. 33: digit offsets at 0x8100 point into overlapping 5-byte glyphs.
_font_lookup_and_glyphs = bytes.fromhex(
    "30 39 22 2A 3E 20 24 34 "  # 0x8100: offsets for digits 0-7.
    "26 28 2E 18 14 1C 10 12 "  # 0x8108: offsets for digits 8-F.
    "F0 80 F0 80 F0 80 80 80 "  # 0x8110
    "F0 50 70 50 F0 50 50 50 "  # 0x8118
    "F0 80 F0 10 F0 80 F0 90 "  # 0x8120
    "F0 90 F0 10 F0 10 F0 90 "  # 0x8128
    "F0 90 90 90 F0 10 10 10 "  # 0x8130
    "10 60 20 20 20 70 A0 A0 "  # 0x8138
    "F0 20 20"  # 0x8140-0x8142
)

# TODO: Load the complete monitor ROM; only font bytes are authentic so far.
# Uninitialised monitor bytes remain placeholders.

# - Memory mappings -

_memory_regions = (
    # 0x0000-0x0FFF: 4 KB RAM (2 KB standard + 2 KB expansion).
    MemoryRegion(
        address=0x0000,
        size=4096,
        writable=True,
    ),
    # 0x8000-0x81FF: 512 bytes ROM for font lookup and glyphs.
    MemoryRegion(
        address=0x8000,
        size=512,
        writable=False,
    ),
)
# Load these blocks after allocation, before enforcing runtime write permissions.
_memory_initialisations = (
    MemoryInitialisation(address=0x1FC, data=_startup_instructions),
    MemoryInitialisation(address=0x8100, data=_font_lookup_and_glyphs),
)

# TODO: Implement FX29 using the 0x8100 lookup table and original ROM addresses.

# Profile definition

COSMAC_VIP_PROFILE = Profile(
    name=_name,
    registers=_registers,
    keypads=_keypads,
    program_load_address=_program_load_address,
    entry_point_address=_entry_point_address,
    instruction_set=_instruction_set,
    memory_regions=_memory_regions,
    memory_initialisations=_memory_initialisations,
    display_refresh_rate_hz=_display_refresh_rate_hz,
    display_plane_count=_display_plane_count,
    display_bit_depth=_display_bit_depth,
    display_resolution=_display_resolution,
    timer_frequency_hz=_timer_frequency_hz,
)
