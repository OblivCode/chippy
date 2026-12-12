"""Address decoding and I/O routing for the 4 KB RCA COSMAC VIP.

References:
- RCA COSMAC VIP Instruction Manual (1978), section V, Logic Description,
  and appendix E, figures E-2 through E-5.
  https://bitsavers.trailing-edge.com/components/rca/cosmac/COSMAC_VIP_Instruction_Manual_1978.pdf
- MAME's VIP implementation, for comparison of memory and I/O decoding.
  https://github.com/mamedev/mame/blob/master/src/mame/rca/vip.cpp

Only the original on-board memory and I/O latches are represented here.
External expansion hardware, cassette signals and video timing are deferred.
"""

from operator import index

from chip.memory import RAM, ROM


class CosmacVIPBus:
    """Connect the CDP1802 to the VIP's RAM, ROM and I/O circuitry.

    The memory components use local addresses. The bus reproduces the
    board's partial address decoding, including the reset-time ROM overlay.
    It satisfies CDP1802Bus structurally; it does not own the CPU clock.
    """

    def __init__(self, ram: RAM, rom: ROM) -> None:
        """Connect existing 4 KB RAM and 512-byte monitor ROM components."""
        if ram.size != 4096:
            raise ValueError("This VIP configuration requires 4096 bytes of RAM")
        if rom.size != 512:
            raise ValueError("The VIP monitor ROM must contain 512 bytes")

        self.ram = ram
        self.rom = rom

        # The optional parallel input has no external device connected.
        self.parallel_input = 0xFF
        self.reset()

    def reset(self) -> None:
        """Restore the startup mapping and clear the display enable signal.

        The physical RUN switch does not erase RAM. The machine handles
        any full reload of the interpreter and game separately.
        The initial keypad and parallel output latch values are deterministic
        emulator defaults, not guaranteed hardware power-on values.
        """
        self.rom_overlay = True
        self.display_enabled = False
        self.selected_key = 0
        self.parallel_output = 0

    def _address(self, address: int) -> int:
        """Validate a CPU address before decoding the hardware signals."""
        address = index(address)
        if not 0 <= address <= 0xFFFF:
            raise ValueError("CPU address must be a 16-bit unsigned integer")
        return address

    def _port(self, port: int) -> int:
        """Validate the CDP1802's seven numbered I/O ports."""
        port = index(port)
        if not 1 <= port <= 7:
            raise ValueError("I/O port must be in the range 1 through 7")
        return port

    def _rom_selected(self, address: int) -> bool:
        """Return whether the ROM chip-select signal is active.

        At startup the latch forces ROM selection. Once released, address
        bit A15 selects ROM when high and RAM when low.
        """
        return self.rom_overlay or bool(address & 0x8000)

    def read(self, address: int) -> int:
        """Read the physical byte selected by the CPU's address.

        ROM decodes nine local address bits; RAM decodes twelve. The
        remaining bits cause mirrors of the same physical storage.
        """
        address = self._address(address)
        if self._rom_selected(address):
            return self.rom.read(address & 0x01FF)
        return self.ram.read(address & 0x0FFF)

    def write(self, address: int, value: int) -> None:
        """Write through to RAM only when the RAM chips are selected.

        ROM selection inhibits the RAM chips, so writes to ROM or to
        overlay-hidden RAM have no effect on either memory component.
        """
        address = self._address(address)
        value = index(value)
        if not 0 <= value <= 0xFF:
            raise ValueError("Bus data must be an eight-bit byte")
        if not self._rom_selected(address):
            self.ram.write(address & 0x0FFF, value)

    def _release_overlay(self, port: int) -> None:
        """Release the startup latch whenever I/O asserts the N2 line.

        OUT 4 is the instruction used by the original monitor, but the
        circuit decodes N2, which is also high for ports 5, 6 and 7.
        """
        if port & 4:
            self.rom_overlay = False

    def input(self, port: int) -> int:
        """Handle an INP instruction and return the byte on the data bus.

        INP 1 enables the display; INP 3 reads the parallel input latch.
        With no other device driving the bus, pull-ups are represented
        by 0xFF. The video enable flag is a stub for the future CDP1861.
        Overlay changes are modeled immediately at this interface; the
        ordering of a same-cycle INP write while booting is not pin-exact.
        """
        port = self._port(port)
        if port == 1:
            self.display_enabled = True
        self._release_overlay(port)

        if port == 3:
            return self.parallel_input
        return 0xFF

    def output(self, port: int, value: int) -> None:
        """Handle an OUT instruction using the VIP's hardware decoding.

        OUT 1 disables video, OUT 2 selects the keypad line sampled by
        EF3, and OUT 3 updates the parallel output latch. N2 releases
        the ROM overlay independently of the byte sent by the CPU.
        The machine will connect these latches to the actual peripherals.
        """
        port = self._port(port)
        value = index(value)
        if not 0 <= value <= 0xFF:
            raise ValueError("Bus data must be an eight-bit byte")

        if port == 1:
            self.display_enabled = False
        elif port == 2:
            self.selected_key = value & 0x0F
        elif port == 3:
            self.parallel_output = value

        self._release_overlay(port)
