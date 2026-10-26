# Chippy

A modern, cycle-accurate CHIP-8 virtual machine and interpreter written in Python 3.10+ using Pygame, packaged and managed with `uv`.

---

## Architecture & Design Decisions

The project is structured with a strict separation between **hardware state/execution** and **presentation/input handling**.


### 1. Decoupled Core (`src/chip/`)

The entire emulator backend lives in `src/chip/` and has **zero dependencies on Pygame, SDL, or GUI frameworks**:

- **`State`**: Pure hardware state representation (4 KB memory, 16 8-bit registers, stack, timers, and a 2048-byte monochrome display buffer).
- **`Processor`**: Implements fetch-decode-execute. Opcodes are decoded using a hierarchical dispatch table for $O(1)$ execution without massive `if/elif` chains.
- **Why this matters**: The core could be embedded into a web server, a terminal CLI, or tested with headless unit tests without ever spinning up a graphics context.

### 2. Standard `bytearray` Over NumPy

Earlier prototypes used NumPy for memory and display buffers. NumPy was intentionally removed in favour of Python standard `bytearray`:

- For a 4 KB RAM and a 64×32 (2048-byte) monochrome display, NumPy array creation and scalar indexing add unnecessary C-API crossing overhead.
- Native Python `bytearray` provides raw byte-level mutable operations, zero external dependencies, and instant startup times.

### 3. Timing: Decoupled Accumulator Architecture

A common flaw in software emulators is pacing loops by busy-waiting (`while time.perf_counter() < next:`), which pegs a CPU core at 100%, or calling `time.sleep(1/600)`, which suffers from OS kernel scheduling jitter (1–3 ms context-switch penalties).

Chippy decouples **CPU frequency (600 Hz)** from **display refresh rate (60 Hz)** using a **fixed-timestep cycle accumulator**:

- Pygame’s `clock.tick(60)` handles thread yielding to the OS, keeping host CPU usage under 0.5%.
- Each 60 Hz frame, elapsed delta time is measured and converted into integer CPU cycles:
  $$\text{cycles} = \left\lfloor\frac{\Delta t}{\text{interval}}\right\rfloor$$
- Leftover microsecond fractions are preserved across frames, guaranteeing mathematically exact cycle pacing with zero drift, regardless of whether the CPU clock is configured for 600 Hz, 1000 Hz, or higher.

---

## Keypad Mapping

CHIP-8 uses a 16-key hexadecimal keypad (`0x0`–`0xF`), mapped to standard QWERTY keys:

```text
CHIP-8 Keypad:          QWERTY Mapping:
[ 1 ] [ 2 ] [ 3 ] [ C ]  --->  [ 1 ] [ 2 ] [ 3 ] [ 4 ]
[ 4 ] [ 5 ] [ 6 ] [ D ]  --->  [ Q ] [ W ] [ E ] [ R ]
[ 7 ] [ 8 ] [ 9 ] [ E ]  --->  [ A ] [ S ] [ D ] [ F ]
[ A ] [ 0 ] [ B ] [ F ]  --->  [ Z ] [ X ] [ C ] [ V ]
```

---

## Getting Started

### Prerequisites

- Python 3.10+
- [`uv`](https://docs.astral.sh/uv/) (recommended) or standard `pip`

### Running a ROM

```bash
# Clone the repository
git clone https://github.com/OblivCode/chippy.git
cd chippy

# Install dependencies and launch
uv run python src/main.py path/to/rom.ch8
```
