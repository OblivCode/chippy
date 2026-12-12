"""Fixed-capacity, byte-addressed writable memory."""

from operator import index


class RAM:
    """Store writable bytes at local addresses starting from zero.

    The bus translates CPU addresses into these local addresses. RAM does
    not know whether its bytes contain instructions, variables or pixels.
    """

    def __init__(self, size: int) -> None:
        """Allocate size bytes, initially zero for deterministic emulation."""
        size = index(size)
        if size <= 0:
            raise ValueError("RAM size must be positive")
        self._data = bytearray(size)

    @property
    def size(self) -> int:
        """Return the storage capacity in bytes."""
        return len(self._data)

    def read(self, address: int) -> int:
        """Read one byte at a local address; reject out-of-range addresses."""
        address = index(address)
        if not 0 <= address < self.size:
            raise IndexError("RAM address out of range")
        return self._data[address]

    def write(self, address: int, value: int) -> None:
        """Replace one byte at a local address.

        Unlike a CPU register, a memory component expects a complete byte
        from the bus. Bytearray rejects values outside 0 through 255.
        """
        address = index(address)
        if not 0 <= address < self.size:
            raise IndexError("RAM address out of range")
        self._data[address] = value

    def load(self, address: int, data: bytes) -> None:
        """Copy a block of bytes into RAM, without changing its capacity.

        The machine uses this to preload an interpreter or program. These
        bytes remain ordinary writable memory. Validate the entire range
        before writing so a failed load cannot leave a partial program.
        """
        address = index(address)
        if not isinstance(data, (bytes, bytearray, memoryview)):
            raise TypeError("RAM data must be bytes-like")
        data = bytes(data)
        end = address + len(data)
        if address < 0 or end > self.size:
            raise IndexError("RAM load range out of bounds")
        self._data[address:end] = data

    def clear(self) -> None:
        """Zero every byte without replacing this memory component.

        This is a machine initialization operation, not an effect of
        resetting the CPU on real hardware.
        """
        self._data[:] = bytes(self.size)
