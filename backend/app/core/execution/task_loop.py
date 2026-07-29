from app.core.action.resolver import ActionResolver
from app.core.execution.engine import ExecutionEngine
from app.core.execution.models import ExecutionRequest
from app.core.task.execution import TaskExecution
from app.core.task.execution_state import (
    TaskExecutionStatus,
)
from app.modules.task.service import TaskService


class TaskExecutionLoop:
    """Coordinate one explicit pass over a Task's Steps."""

    def __init__(
        self,
        task_service: TaskService,
        action_resolver: ActionResolver,
        execution_engine: ExecutionEngine,
    ) -> None:
        self.task_service = task_service
        self.action_resolver = action_resolver
        self.execution_engine = execution_engine

    async def run(
        self,
        task_id: str,
    ) -> list[TaskExecution]:
        self.task_service.get_task(task_id)
        steps = sorted(
            self.task_service.list_steps(task_id),
            key=lambda step: step.order,
        )
        executions: list[TaskExecution] = []

        for step in steps:
            decision = self.action_resolver.resolve(step)
            request = ExecutionRequest(
                step_id=decision.step_id,
                tool_name=decision.tool_name,
                arguments=decision.arguments,
            )
            execution = await self.execution_engine.execute(
                request
            )
            executions.append(execution)
            if (
                execution.status
                is TaskExecutionStatus.FAILED
            ):
                break

        return executions
