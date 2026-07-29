import json

from app.core.contracts.tool import ToolProvider
from app.core.execution.models import ExecutionRequest
from app.core.task.execution import TaskExecution
from app.core.task.execution_state import TaskExecutionStatus
from app.modules.task.service import TaskService


class ExecutionEngine:
    """Coordinate one explicit tool execution lifecycle."""

    def __init__(
        self,
        task_service: TaskService,
        tool_provider: ToolProvider,
    ) -> None:
        self.task_service = task_service
        self.tool_provider = tool_provider

    async def execute(
        self,
        request: ExecutionRequest,
    ) -> TaskExecution:
        self.task_service.get_step(request.step_id)
        execution = self.task_service.create_execution(
            request.step_id
        )
        running = self.task_service.update_execution_status(
            execution.execution_id,
            TaskExecutionStatus.RUNNING,
        )

        try:
            value = await self.tool_provider.execute(
                request.tool_name,
                dict(request.arguments),
            )
            result = self._normalize_result(value)
        except Exception as error:
            return self.task_service.update_execution_status(
                running.execution_id,
                TaskExecutionStatus.FAILED,
                result=None,
                error=str(error),
            )

        return self.task_service.update_execution_status(
            running.execution_id,
            TaskExecutionStatus.COMPLETED,
            result=result,
            error=None,
        )

    @staticmethod
    def _normalize_result(value: object) -> str:
        if isinstance(value, str):
            return value
        return json.dumps(
            value,
            ensure_ascii=False,
            sort_keys=True,
        )
