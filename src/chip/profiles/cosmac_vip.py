"""4 KB RCA COSMAC VIP configured to run the original CHIP-8 interpreter.

Reference: RCA COSMAC VIP Instruction Manual (1978), sections II and V
and appendix C (interpreter and memory layout).
https://bitsavers.trailing-edge.com/components/rca/cosmac/COSMAC_VIP_Instruction_Manual_1978.pdf

The original firmware is supplied externally. CHIP-8 registers, timer
updates and instruction behaviour belong to the running interpreter,
not to a second high-level implementation in the profile.
"""

from chip.bus.cosmac_vip import CosmacVIPBus
from chip.models import MemoryInitialisation, Profile
from chip.processors.cdp1802 import CDP1802


COSMAC_VIP_PROFILE = Profile(
    name="COSMAC VIP",
    clock_frequency=1_760_640,
    processor=CDP1802,
    bus=CosmacVIPBus,

    # Normal CPU-visible ranges are larger than the physical memory.
    # The VIP bus implements mirroring and the startup ROM overlay.
    ram={
        "ram": {
            "size": 4096,
            "range": (0x0000, 0x7FFF),
        },
    },
    rom={
        "monitor": {
            "size": 512,
            "range": (0x8000, 0xFFFF),
        },
    },

    # Logical assertion states: INT, DMA and EF inputs are active low.
    # Q is an active-high programmable CPU output.
    signals={
        "interrupt": False,
        "dma_in": False,
        "dma_out": False,
        "ef1": False,
        "ef2": False,
        "ef3": False,
        "ef4": False,
        "q": False,
    },

    # Add the CDP1861 and hexadecimal keypad once implemented.
    controllers={},
    peripherals={},

    # Preloading replaces manual keypad or cassette entry for now.
    program_memory="ram",
    program_load_address=0x0200,
    memory_initialisations=(
        MemoryInitialisation(
            target="ram",
            address=0x0000,
            source="interpreter",
            size=512,
        ),
    ),
)
