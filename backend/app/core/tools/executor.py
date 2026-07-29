from app.core.tools.registry import ToolRegistry


class ToolExecutor:
    """Resolve and execute registered tools."""

    def __init__(
        self,
        registry: ToolRegistry,
    ):
        self.registry = registry

    async def execute(
        self,
        tool_name: str,
        arguments: dict[str, object],
    ) -> object:
        tool = self.registry.get(tool_name)

        return await tool.execute(
            **arguments
        )
