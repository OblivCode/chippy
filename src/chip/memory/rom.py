"""Fixed-capacity, byte-addressed read-only memory."""

from operator import index


class ROM:
    """Store immutable firmware bytes at local addresses starting from zero.

    The bus decides where these bytes appear in the CPU address space.
    Writes to a selected ROM have no effect on its contents.
    """

    def __init__(self, data: bytes) -> None:
        """Keep an immutable copy of the supplied firmware."""
        if not isinstance(data, (bytes, bytearray, memoryview)):
            raise TypeError("ROM data must be bytes-like")
        self._data = bytes(data)
        if not self._data:
            raise ValueError("ROM must contain at least one byte")

    @property
    def size(self) -> int:
        """Return the storage capacity in bytes."""
        return len(self._data)

    def read(self, address: int) -> int:
        """Read one byte at a local address; reject out-of-range addresses."""
        address = index(address)
        if not 0 <= address < self.size:
            raise IndexError("ROM address out of range")
        return self._data[address]

    def write(self, address: int, value: int) -> None:
        """Ignore writes to read-only memory."""
        pass
