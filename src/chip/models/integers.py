"""Small unsigned values that behave like fixed-width hardware registers.

Python integers do not overflow. Hardware registers discard bits that
cannot fit in their storage, so these classes do the same on every write.
Arithmetic itself uses Python integers, preserving carry information.
"""

from operator import index


class _Unsigned:
    """Shared storage behaviour for the concrete unsigned widths."""

    __slots__ = ("_value",)
    _mask: int

    def __init__(self, value: int = 0) -> None:
        """Create a value, wrapping it to the supported bit width."""
        self.value = value

    @property
    def value(self) -> int:
        """Return the stored value as an ordinary Python integer."""
        return self._value

    @value.setter
    def value(self, value: int) -> None:
        """Keep only the bits that fit; negative integers wrap as well.

        For example, an eight-bit value stores 256 as 0 and -1 as 255.
        Non-integer inputs are rejected rather than silently truncated.
        """
        self._value = index(value) & self._mask


class UInt4(_Unsigned):
    """Four-bit unsigned value (0 through 15)."""

    __slots__ = ()
    _mask = 0xF


class UInt8(_Unsigned):
    """Eight-bit unsigned value (0 through 255)."""

    __slots__ = ()
    _mask = 0xFF


class UInt16(_Unsigned):
    """Sixteen-bit unsigned value (0 through 65535)."""

    __slots__ = ()
    _mask = 0xFFFF
