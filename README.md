# Chippy

Chippy is a Python 3.10+ CHIP-8 emulation project under active core redevelopment. The first target is the original COSMAC VIP. Cycle-level emulation is the goal; the precise accuracy boundary and scheduling model are not yet decided or verified.

## Current status

The profile and memory/register specifications are present. Machine state, instruction execution, timing, ROM loading and the frontend are not yet implemented in the rebuilt core. There is currently no runnable emulator entry point.

## Development

Install [uv](https://docs.astral.sh/uv/) and run `uv sync` from the repository root. Run `uv run pytest` once development dependencies have been installed.

## Design and research

- [Core architecture (provisional)](docs/architecture/core-architecture.md)
- [COSMAC VIP display timing research](docs/reference/cosmac-vip/display-timing.md)

The core is intended to be independent of presentation and host input libraries. Historical reference notes are research, not evidence of implemented accuracy.
