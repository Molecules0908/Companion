import json

import pytest

from app.core.tools.execution_context import (
    ToolExecutionContext,
    bind_tool_execution_context,
    reset_tool_execution_context,
)
from app.core.tools.executor import ToolExecutor
from app.core.tools.provider import ExecutorToolProvider
from app.core.tools.registry import ToolRegistry
from app.modules.task.service import TaskService
from app.modules.task.sqlite_store import SQLiteTaskStore
from app.plugins.tools.task import (
    CreateTaskStepTool,
    ListTaskStepsTool,
)


def make_service(tmp_path) -> TaskService:
    return TaskService(
        SQLiteTaskStore(tmp_path / "task.db")
    )


def make_provider(
    service: TaskService,
) -> ExecutorToolProvider:
    registry = ToolRegistry()
    registry.register(CreateTaskStepTool(service))
    registry.register(ListTaskStepsTool(service))
    return ExecutorToolProvider(ToolExecutor(registry))


async def execute_as(
    provider: ExecutorToolProvider,
    *,
    user_id: str,
    tool_name: str,
    arguments: dict[str, object],
) -> object:
    token = bind_tool_execution_context(
        ToolExecutionContext(user_id=user_id)
    )
    try:
        return await provider.execute(
            tool_name,
            arguments,
        )
    finally:
        reset_tool_execution_context(token)


def test_step_tool_definitions_do_not_expose_user_id(
    tmp_path,
):
    service = make_service(tmp_path)
    tools = [
        CreateTaskStepTool(service),
        ListTaskStepsTool(service),
    ]

    assert [tool.name for tool in tools] == [
        "create_task_step",
        "list_task_steps",
    ]
    assert tools[0].parameters == {
        "type": "object",
        "properties": {
            "task_id": {"type": "string"},
            "title": {"type": "string"},
            "order": {"type": "integer"},
        },
        "required": ["task_id", "title", "order"],
        "additionalProperties": False,
    }
    assert tools[1].parameters == {
        "type": "object",
        "properties": {
            "task_id": {"type": "string"},
        },
        "required": ["task_id"],
        "additionalProperties": False,
    }


@pytest.mark.anyio
async def test_create_step_uses_context_and_returns_json(
    tmp_path,
):
    service = make_service(tmp_path)
    provider = make_provider(service)
    task = service.create_task(
        "user-a",
        "Plan a trip",
        "Create an itinerary.",
    )
    arguments: dict[str, object] = {
        "task_id": task.task_id,
        "title": "Book travel",
        "order": 1,
        "user_id": "forged-user",
    }

    result = await execute_as(
        provider,
        user_id="user-a",
        tool_name="create_task_step",
        arguments=arguments,
    )

    assert isinstance(result, dict)
    assert result["task_id"] == task.task_id
    assert result["title"] == "Book travel"
    assert result["status"] == "PENDING"
    assert result["order"] == 1
    assert len(service.list_steps(task.task_id)) == 1
    assert arguments["user_id"] == "forged-user"
    json.dumps(result)


@pytest.mark.anyio
async def test_list_steps_returns_ordered_json(tmp_path):
    service = make_service(tmp_path)
    provider = make_provider(service)
    task = service.create_task(
        "user-a",
        "Plan a trip",
        "Create an itinerary.",
    )
    service.create_step(task.task_id, "Pack", 2)
    service.create_step(task.task_id, "Book", 1)

    result = await execute_as(
        provider,
        user_id="user-a",
        tool_name="list_task_steps",
        arguments={"task_id": task.task_id},
    )

    assert isinstance(result, list)
    assert [step["title"] for step in result] == [
        "Book",
        "Pack",
    ]
    json.dumps(result)


@pytest.mark.anyio
@pytest.mark.parametrize(
    "tool_name,arguments",
    [
        (
            "create_task_step",
            {"title": "Private", "order": 1},
        ),
        ("list_task_steps", {}),
    ],
)
async def test_step_tools_reject_other_users_task(
    tmp_path,
    tool_name,
    arguments,
):
    service = make_service(tmp_path)
    provider = make_provider(service)
    task = service.create_task(
        "user-a",
        "Private task",
        "Do not expose.",
    )

    with pytest.raises(PermissionError):
        await execute_as(
            provider,
            user_id="user-b",
            tool_name=tool_name,
            arguments={
                "task_id": task.task_id,
                "user_id": "user-a",
                **arguments,
            },
        )

    assert service.list_steps(task.task_id) == []


@pytest.mark.anyio
async def test_create_step_rejects_boolean_order(tmp_path):
    service = make_service(tmp_path)
    provider = make_provider(service)
    task = service.create_task(
        "user-a",
        "Task",
        "Description.",
    )

    with pytest.raises(
        ValueError,
        match="order must be an integer",
    ):
        await execute_as(
            provider,
            user_id="user-a",
            tool_name="create_task_step",
            arguments={
                "task_id": task.task_id,
                "title": "Step",
                "order": True,
            },
        )


@pytest.mark.anyio
@pytest.mark.parametrize(
    "tool_factory,arguments",
    [
        (
            CreateTaskStepTool,
            {
                "task_id": "task-1",
                "title": "Step",
                "order": 1,
            },
        ),
        (ListTaskStepsTool, {"task_id": "task-1"}),
    ],
)
async def test_step_tools_require_system_context(
    tmp_path,
    tool_factory,
    arguments,
):
    tool = tool_factory(make_service(tmp_path))

    with pytest.raises(
        RuntimeError,
        match="Tool execution context is required",
    ):
        await tool.execute(**arguments)
