from app.core.contracts.tool import ToolProvider
from app.core.tools.executor import ToolExecutor
from app.core.tools.execution_context import (
    get_tool_execution_context,
)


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
        context = get_tool_execution_context()
        if context is not None:
            arguments = {
                **arguments,
                "user_id": context.user_id,
                "_tool_execution_context": context,
            }

        return await self.executor.execute(
            tool_name,
            arguments,
        )
