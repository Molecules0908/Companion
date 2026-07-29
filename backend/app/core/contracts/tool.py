from abc import ABC, abstractmethod


class ToolProvider(ABC):
    """Core contract for executing a named tool."""

    @abstractmethod
    async def execute(
        self,
        tool_name: str,
        arguments: dict[str, object],
    ) -> object:
        """Execute a tool with the supplied arguments."""

