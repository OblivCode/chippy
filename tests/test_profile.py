"""Smoke tests for the hardware profile, not emulation accuracy."""

from chip.bus.cosmac_vip import CosmacVIPBus
from chip.processors.cdp1802 import CDP1802
from chip.profiles.cosmac_vip import COSMAC_VIP_PROFILE


def test_vip_profile_hardware_configuration():
    profile = COSMAC_VIP_PROFILE
    assert profile.processor is CDP1802
    assert profile.bus is CosmacVIPBus
    assert profile.ram == {"main": 4096}
    assert profile.rom == {"monitor": 512}
    assert profile.program_memory == "main"
    assert profile.program_load_address == 0x0200
    assert profile.signals == dict.fromkeys(
        ("interrupt", "dma_in", "dma_out", "ef1", "ef2", "ef3", "ef4", "q"),
        False,
    )


def test_vip_profile_initialisation_fits_memory():
    profile = COSMAC_VIP_PROFILE
    for block in profile.memory_initialisations:
        assert block.address >= 0
        assert block.size > 0
        assert block.address + block.size <= profile.ram[block.target]
    assert profile.memory_initialisations[0].source == "interpreter"
    assert profile.memory_initialisations[0].address == 0
    assert profile.memory_initialisations[0].size == 512
