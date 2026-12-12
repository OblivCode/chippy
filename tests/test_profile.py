"""Smoke tests for the existing profile data, not emulation accuracy."""

from chip.models import MemoryRegister
from chip.profiles.cosmac_vip import COSMAC_VIP_PROFILE


def test_vip_profile_register_mapping():
    profile = COSMAC_VIP_PROFILE
    registers = [register for register in profile.registers if isinstance(register, MemoryRegister)]
    assert [(register.name, register.address) for register in registers] == [
        (f"V{index:X}", 0x0EF0 + index) for index in range(16)
    ]


def test_vip_profile_initialisation_fits_memory():
    profile = COSMAC_VIP_PROFILE
    for block in profile.memory_initialisations:
        assert any(
            region.address <= block.address
            and block.address + len(block.data) <= region.address + region.size
            for region in profile.memory_regions
        )
