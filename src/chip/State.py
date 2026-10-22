from pathlib import Path
from chip.Fontset import FONTSET
import time

class State:
    rom_start_addr = 0x200
    fontset_start_addr = 0x50

    def __init__(self):
        # The 4096 bytes of memory
        self.memory = bytearray(4096)
        # The 16 8-bit registers (V0 to VF)
        self.registers = bytearray(16)
        # The 16-bit index register I
        self.index_register = 0
        # The 16-bit program counter PC
        self.program_counter = 0x200
        # The stack and stack pointer
        self.stack = [0] * 16
        # 8-bit stack pointer
        self.stack_pointer = 0
        # 8-bit delay timer
        self.delay_timer = 0
        # 8-bit sound timer
        self.sound_timer = 0
        # 16 8-bit input keys
        self.keypad = [0] * 16
        # 64x32 monochrome display. 0 = off, 1 = on
        self.display_memory = bytearray(64 * 32)
        # Current opcode being processed
        self.opcode = 0
        # Time of last timer tick
        self.last_timer_tick: float = 0.0
        

    # Load functions
    def loadFontset(self, fontset: bytes | None = None):
        """
        Load fontset into memory from 0x50.
        """
        fontset: bytes
        if fontset is None:
            fontset = FONTSET

        end_addr = self.fontset_start_addr + len(fontset)
        self.memory[self.fontset_start_addr:end_addr] = fontset

    def loadROM(self, rom: str | Path | bytes | bytearray):
        """
        Load ROM into memory from 0x200.
        """
        data: bytes
        if isinstance(rom, Path):
            data = rom.read_bytes()
        elif isinstance(rom, str):
            data = Path(rom).read_bytes()
        elif isinstance(rom, bytes):
            data = rom
        elif isinstance(rom, bytearray):
            data = bytes(rom)
        else:
            raise TypeError("filename must be a string, Path, bytes, or bytearray")


        start_addr = self.rom_start_addr
        end_addr = start_addr + len(data)
        self.memory[start_addr:end_addr] = data

    # Memory access functions
    def clearDisplayMemory(self):
        self.display_memory = bytearray(64 * 32)

    def pushStack(self, value: int):
        self.stack[self.stack_pointer] = value
        self.stack_pointer += 1

    def popStack(self) -> int:
        self.stack_pointer -= 1
        return self.stack[self.stack_pointer]


