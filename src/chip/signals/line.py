"""Shared logical signal lines for hardware connections."""


class Signal:
    """Represent a persistent, single-driver logical hardware signal.

    Connected components share the same instance. Writing changes the
    current state; reading does not consume it or invoke another device.

    True means asserted, not necessarily a high electrical voltage.
    The connected hardware defines polarity and when it samples the line.
    Edge timing and electrical multi-driver behaviour are not modeled.
    """

    def __init__(self, initial: bool = False) -> None:
        """Create a signal with its initial logical state."""
        self.write(initial)

    def read(self) -> bool:
        """Return the current state without changing it."""
        return self._state

    def write(self, state: bool) -> None:
        """Set the logical state until the driver changes it again."""
        if not isinstance(state, bool):
            raise TypeError("Signal state must be a boolean")
        self._state = state
