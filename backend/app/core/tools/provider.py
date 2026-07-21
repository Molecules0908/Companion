from app.core.contracts.tool import ToolProvider
from app.core.tools.executor import ToolExecutor


class ExecutorToolProvider(ToolProvider):
    """Tool provider backed by a ToolExecutor."""

    def __init__(
        self,
        executor: ToolExecutor,
    ) -> None:
        self.executor = executor

    async def execute(
        self,
        tool_name: str,
        arguments: dict[str, object],
    ) -> object:
        return await self.executor.execute(
            tool_name,
            arguments,
        )

