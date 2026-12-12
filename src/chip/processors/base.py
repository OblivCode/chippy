from abc import ABC, abstractmethod


class Processor(ABC):
    """Base class for physical and virtual processors."""

    @abstractmethod
    def reset(self) -> None:
        """Reset the processor according to its architecture."""
        ...

    @abstractmethod
    def step_cycle(self) -> None:
        """Advance by one native machine cycle."""
        ...
