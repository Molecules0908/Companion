from abc import ABC, abstractmethod

from app.core.tools.definition import ToolDefinition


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

    @property
    def parameters(
        self,
    ) -> dict[str, object]:
        """Return the tool's parameter description."""

        return {
            "type": "object",
            "properties": {},
            "additionalProperties": False,
        }

    @property
    def definition(
        self,
    ) -> ToolDefinition:
        """Return discoverable metadata for the tool."""

        return ToolDefinition(
            name=self.name,
            description=self.description,
            parameters=self.parameters,
        )

    @abstractmethod
    async def execute(
        self,
        **arguments: object,
    ) -> object:
        """Execute the tool with keyword arguments."""
