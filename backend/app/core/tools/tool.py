from abc import ABC, abstractmethod


class Tool(ABC):
    """Core interface for an executable tool."""

    @property
    @abstractmethod
    def name(
        self,
    ) -> str:
        """Return the unique tool name."""

    @property
    @abstractmethod
    def description(
        self,
    ) -> str:
        """Return a human-readable tool description."""

    @abstractmethod
    async def execute(
        self,
        **arguments: object,
    ) -> object:
        """Execute the tool with keyword arguments."""
