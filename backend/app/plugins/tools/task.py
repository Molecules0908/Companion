from app.core.task.models import Task
from app.core.task.state import TaskStatus
from app.core.tools.execution_context import (
    ToolExecutionContext,
)
from app.core.tools.tool import Tool
from app.modules.task.service import TaskService


_CONTEXT_ARGUMENT = "_tool_execution_context"


def _get_execution_context(
    arguments: dict[str, object],
) -> ToolExecutionContext:
    context = arguments.get(_CONTEXT_ARGUMENT)
    if not isinstance(context, ToolExecutionContext):
        raise RuntimeError(
            "Tool execution context is required"
        )
    return context


def _require_string(
    arguments: dict[str, object],
    name: str,
) -> str:
    value = arguments.get(name)
    if not isinstance(value, str):
        raise ValueError(f"{name} must be a string")
    return value


def _serialize_task(task: Task) -> dict[str, str]:
    return {
        "task_id": task.task_id,
        "user_id": task.user_id,
        "title": task.title,
        "description": task.description,
        "status": task.status.value,
        "created_at": task.created_at.isoformat(),
        "updated_at": task.updated_at.isoformat(),
    }


class CreateTaskTool(Tool):
    def __init__(self, task_service: TaskService) -> None:
        self.task_service = task_service

    @property
    def name(self) -> str:
        return "create_task"

    @property
    def description(self) -> str:
        return "Create a task for the current user."

    @property
    def parameters(self) -> dict[str, object]:
        return {
            "type": "object",
            "properties": {
                "title": {"type": "string"},
                "description": {"type": "string"},
            },
            "required": ["title", "description"],
            "additionalProperties": False,
        }

    async def execute(
        self,
        **arguments: object,
    ) -> object:
        context = _get_execution_context(arguments)
        task = self.task_service.create_task(
            user_id=context.user_id,
            title=_require_string(arguments, "title"),
            description=_require_string(
                arguments,
                "description",
            ),
        )
        return _serialize_task(task)


class ListTasksTool(Tool):
    def __init__(self, task_service: TaskService) -> None:
        self.task_service = task_service

    @property
    def name(self) -> str:
        return "list_tasks"

    @property
    def description(self) -> str:
        return "List tasks for the current user."

    async def execute(
        self,
        **arguments: object,
    ) -> object:
        context = _get_execution_context(arguments)
        return [
            _serialize_task(task)
            for task in self.task_service.list_tasks(
                context.user_id
            )
        ]


class UpdateTaskStatusTool(Tool):
    def __init__(self, task_service: TaskService) -> None:
        self.task_service = task_service

    @property
    def name(self) -> str:
        return "update_task_status"

    @property
    def description(self) -> str:
        return "Update the status of a current user's task."

    @property
    def parameters(self) -> dict[str, object]:
        return {
            "type": "object",
            "properties": {
                "task_id": {"type": "string"},
                "status": {
                    "type": "string",
                    "enum": [
                        status.value
                        for status in TaskStatus
                    ],
                },
            },
            "required": ["task_id", "status"],
            "additionalProperties": False,
        }

    async def execute(
        self,
        **arguments: object,
    ) -> object:
        context = _get_execution_context(arguments)
        task_id = _require_string(
            arguments,
            "task_id",
        )
        status_value = _require_string(
            arguments,
            "status",
        )
        task = self.task_service.get_task(task_id)
        if task.user_id != context.user_id:
            raise PermissionError(
                "Task does not belong to current user"
            )

        try:
            status = TaskStatus(status_value)
        except ValueError:
            raise ValueError(
                f"Invalid task status: {status_value}"
            ) from None

        updated = self.task_service.update_status(
            task_id,
            status,
        )
        return _serialize_task(updated)
