# Chippy

Chippy is a Python 3.10+ CHIP-8 emulation project under active core redevelopment. The first target is the original COSMAC VIP, running its interpreter on an emulated CDP1802. Machine-cycle accuracy is the goal; implemented behaviour still requires verification.

## Current status

The CDP1802, RAM and ROM components, VIP bus and initial machine composition are implemented. The CDP1861 video controller, video-driven interrupts and DMA scheduling, audio and presentation are still pending. There is no runnable graphical emulator yet. The older CHIP-8 profile specifications are provisional and are not used by the hardware machine.

## Development

Install [uv](https://docs.astral.sh/uv/) and run `uv sync` from the repository root. Run `uv run pytest` once development dependencies have been installed.

### Local firmware

Supply your own lawfully obtained 512-byte VIP monitor and 512-byte CHIP-8 interpreter files. Suggested local paths are `firmware/cosmac_vip/monitor.bin` and `firmware/cosmac_vip/interpreter.bin`. Firmware is not bundled and the firmware directory is ignored by Git. The original system and interpreter are credited to RCA and Joseph Weisbecker; see appendices B and C of the [1978 VIP instruction manual](https://bitsavers.trailing-edge.com/components/rca/cosmac/COSMAC_VIP_Instruction_Manual_1978.pdf).

The machine can be constructed in Python with explicit paths:

```python
from chip.machine import CosmacVIPMachine

machine = CosmacVIPMachine.from_files(
    "firmware/cosmac_vip/monitor.bin",
    "firmware/cosmac_vip/interpreter.bin",
    "/path/to/game.ch8",
)

machine.step_cycle()
```

This is a headless development API, not a complete emulator. Startup and program execution have not yet been verified with the original firmware.

## Design and research

- [Modular processors](docs/architecture/modular-processors.md)
- [Core architecture (provisional)](docs/architecture/core-architecture.md)
- [COSMAC VIP display timing research](docs/reference/cosmac-vip/display-timing.md)

The core is intended to be independent of presentation and host input libraries. Historical reference notes are research, not evidence of implemented accuracy.
