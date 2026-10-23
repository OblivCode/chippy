# CHIP-8 Emulator (`chip`)

This package contains the core emulator logic and hardware state representation for the CHIP-8 virtual machine. It is designed to be decoupled from presentation and input display drivers, exposing a clean interface for executing emulation cycles.

---

## Architecture & Modules

### 1. [`State.py`](State.py) — Virtual Machine State
Maintains the complete hardware memory and register configuration:
- **Memory**: 4,096 bytes (`bytearray(4096)`).
  - `0x000`–`0x1FF`: Reserved for interpreter & fontset.
  - `0x050`: Standard fontset load address (`fontset_start_addr`).
  - `0x200`: Standard program/ROM entry point (`rom_start_addr`).
- **Registers**: 16 8-bit general-purpose registers (`V0` through `VF`). `VF` doubles as a carry/collision flag.
- **Index Register (`I`)**: 16-bit address register.
- **Program Counter (`PC`)**: 16-bit address register pointing to current instruction (starts at `0x200`).
- **Stack & Stack Pointer (`stack`, `stack_pointer`)**: 16 levels of 16-bit return addresses.
- **Timers**: 8-bit `delay_timer` and `sound_timer` decrementing at 60 Hz.
- **Display Buffer (`display_memory`)**: 64×32 monochrome pixel array (`bytearray(2048)`), where `1` represents an active pixel and `0` is blank.
- **Keypad (`keypad`)**: 16-element array tracking pressed states (`0` or `1`) for keys `0x0` through `0xF`.

**Key Methods:**
- `loadFontset(fontset=None)`: Loads standard or custom 80-byte sprite fonts at address `0x050`.
- `loadROM(rom)`: Reads and loads ROM binary data into RAM starting at address `0x200`.

---

### 2. [`Processor.py`](Processor.py) — CPU Execution Cycle
Implements the fetch-decode-execute loop and 60 Hz timer updates:
- **`cycle(state: State)`**:
  1. **Fetch**: Combines two consecutive memory bytes at `PC` to form a 16-bit big-endian opcode.
  2. **Advance**: Increments `PC` by 2.
  3. **Execute**: Dispatches the opcode via `_executeOpcode(state)`.
  4. **Timers**: Checks elapsed time using `time.perf_counter()`; decrements `delay_timer` and `sound_timer` when at or above the 60 Hz threshold (`1/60s`).

---

### 3. [`Fontset.py`](Fontset.py) — Built-in Sprites
- Contains the 80-byte standard CHIP-8 font set (`FONTSET`).
- Defines 5-byte tall 4×5 monochrome bitmap characters representing hex digits `0` through `F`.

---

### 4. [`Keypad.py`](Keypad.py) — Hex Keypad & Input Translation
Maps modern QWERTY keyboards to the standard 4×4 hexadecimal CHIP-8 keypad layout:

```text
CHIP-8 Keypad:          QWERTY Mapping:
1  2  3  C              1  2  3  4
4  5  6  D     --->     Q  W  E  R
7  8  9  E              A  S  D  F
A  0  B  F              Z  X  C  V
```

---

### 5. [`__init__.py`](__init__.py) — Public API Interface
Exports the primary entry points:
- [`State`](State.py): Machine state class.
- [`cycle`](Processor.py): Execution step function.
- [`FONTSET`](Fontset.py): Default font byte sequence.


---

## Basic Usage
```python
from chip import State, cycle
# Initialize state and load assets
state = State()
state.loadFontset()
state.loadROM("path/to/game.ch8")
# Inside your main application loop:
cycle(state)
```