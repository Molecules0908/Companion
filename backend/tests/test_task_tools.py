import json

import pytest

from app.core.task import TaskStatus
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
    CreateTaskTool,
    ListTasksTool,
    UpdateTaskStatusTool,
)


def make_service(tmp_path) -> TaskService:
    return TaskService(
        SQLiteTaskStore(tmp_path / "task.db")
    )


def make_provider(
    service: TaskService,
) -> ExecutorToolProvider:
    registry = ToolRegistry()
    registry.register(CreateTaskTool(service))
    registry.register(ListTasksTool(service))
    registry.register(UpdateTaskStatusTool(service))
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


def test_task_tool_definitions_do_not_expose_user_id(
    tmp_path,
):
    service = make_service(tmp_path)
    tools = [
        CreateTaskTool(service),
        ListTasksTool(service),
        UpdateTaskStatusTool(service),
    ]

    assert [tool.name for tool in tools] == [
        "create_task",
        "list_tasks",
        "update_task_status",
    ]
    for tool in tools:
        properties = tool.parameters["properties"]
        assert isinstance(properties, dict)
        assert "user_id" not in properties
        assert "_tool_execution_context" not in properties


@pytest.mark.anyio
async def test_create_task_uses_injected_user_and_returns_json(
    tmp_path,
):
    service = make_service(tmp_path)
    provider = make_provider(service)
    arguments: dict[str, object] = {
        "title": "Plan a trip",
        "description": "Create an itinerary.",
        "user_id": "forged-user",
    }

    result = await execute_as(
        provider,
        user_id="system-user",
        tool_name="create_task",
        arguments=arguments,
    )

    assert isinstance(result, dict)
    assert result["user_id"] == "system-user"
    assert result["title"] == "Plan a trip"
    assert result["status"] == "PENDING"
    assert service.list_tasks("forged-user") == []
    assert len(service.list_tasks("system-user")) == 1
    assert arguments["user_id"] == "forged-user"
    json.dumps(result)


@pytest.mark.anyio
async def test_list_tasks_returns_only_injected_user_tasks(
    tmp_path,
):
    service = make_service(tmp_path)
    provider = make_provider(service)
    own = service.create_task(
        "user-a",
        "Own task",
        "Visible.",
    )
    service.create_task(
        "user-b",
        "Private task",
        "Hidden.",
    )

    result = await execute_as(
        provider,
        user_id="user-a",
        tool_name="list_tasks",
        arguments={"user_id": "user-b"},
    )

    assert isinstance(result, list)
    assert [item["task_id"] for item in result] == [
        own.task_id
    ]
    assert all(
        item["user_id"] == "user-a"
        for item in result
    )
    json.dumps(result)


@pytest.mark.anyio
async def test_update_task_status_returns_persisted_json(
    tmp_path,
):
    service = make_service(tmp_path)
    provider = make_provider(service)
    task = service.create_task(
        "user-a",
        "Own task",
        "Update me.",
    )

    result = await execute_as(
        provider,
        user_id="user-a",
        tool_name="update_task_status",
        arguments={
            "task_id": task.task_id,
            "status": "RUNNING",
        },
    )

    assert isinstance(result, dict)
    assert result["task_id"] == task.task_id
    assert result["status"] == "RUNNING"
    assert (
        service.get_task(task.task_id).status
        is TaskStatus.RUNNING
    )
    json.dumps(result)


@pytest.mark.anyio
async def test_update_rejects_task_owned_by_another_user(
    tmp_path,
):
    service = make_service(tmp_path)
    provider = make_provider(service)
    task = service.create_task(
        "user-a",
        "Private task",
        "Do not update.",
    )

    with pytest.raises(PermissionError):
        await execute_as(
            provider,
            user_id="user-b",
            tool_name="update_task_status",
            arguments={
                "task_id": task.task_id,
                "status": "COMPLETED",
                "user_id": "user-a",
            },
        )

    assert (
        service.get_task(task.task_id).status
        is TaskStatus.PENDING
    )


@pytest.mark.anyio
@pytest.mark.parametrize(
    "tool_factory,arguments",
    [
        (
            CreateTaskTool,
            {
                "title": "Task",
                "description": "Description.",
            },
        ),
        (ListTasksTool, {}),
        (
            UpdateTaskStatusTool,
            {
                "task_id": "missing",
                "status": "RUNNING",
            },
        ),
    ],
)
async def test_task_tools_require_system_context(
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
