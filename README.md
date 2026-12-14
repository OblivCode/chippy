# Chippy

Chippy is a Python 3.10+ CHIP-8 emulation project under active core redevelopment. The first target is the original COSMAC VIP, running its interpreter on an emulated CDP1802. Machine-cycle accuracy is the goal; implemented behaviour still requires verification.

## Current status

The CDP1802, RAM and ROM components, VIP bus, shared CPU signal lines and hardware-based VIP profile are implemented. The generic machine can now construct RAM, ROM, signal lines and a mapped bus from a profile and preload external firmware into RAM. CPU integration, program loading, reset, peripheral signal wiring, CDP1861 video controller, scheduling, audio and presentation are pending. There is no runnable emulator entry point.

## Development

Install [uv](https://docs.astral.sh/uv/) and run `uv sync` from the repository root. Run `uv run pytest` once development dependencies have been installed.

### Local firmware

Supply your own lawfully obtained 512-byte VIP monitor and 512-byte CHIP-8 interpreter files. Suggested local paths are `firmware/cosmac_vip/monitor.bin` and `firmware/cosmac_vip/interpreter.bin`. Firmware is not bundled and the firmware directory is ignored by Git. The original system and interpreter are credited to RCA and Joseph Weisbecker; see the [1978 VIP instruction manual](https://bitsavers.trailing-edge.com/components/rca/cosmac/COSMAC_VIP_Instruction_Manual_1978.pdf).

## Design and research

- [Modular processors](docs/architecture/modular-processors.md)
- [Core architecture (provisional)](docs/architecture/core-architecture.md)
- [COSMAC VIP display timing research](docs/reference/cosmac-vip/display-timing.md)

The core is intended to be independent of presentation and host input libraries. Historical reference notes are research, not evidence of implemented accuracy.
