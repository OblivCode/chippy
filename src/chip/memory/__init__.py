"""Physical memory components, independent of the machine address map."""

from .ram import RAM
from .rom import ROM

__all__ = ["RAM", "ROM"]
