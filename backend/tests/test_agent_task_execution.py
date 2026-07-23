import json

import pytest

from app.core.agent import (
    AgentController,
    AgentLoop,
    FinalAnswer,
    ToolCall,
)
from app.core.runtime.builder import build_runtime
from app.core.tools.execution_context import (
    get_tool_execution_context,
)
from app.core.tools.executor import ToolExecutor
from app.core.tools.provider import ExecutorToolProvider
from app.core.tools.registry import ToolRegistry
from app.modules.task.service import TaskService
from app.modules.task.sqlite_store import SQLiteTaskStore
from app.plugins.tools.task import CreateTaskTool


class CreateTaskReasoner:
    def __init__(self) -> None:
        self.states = []

    async def reason(self, state):
        self.states.append(state)
        if not state.tool_results:
            return ToolCall(
                call_id="call-1",
                tool_name="create_task",
                arguments={
                    "title": "Plan a trip",
                    "description": "Create an itinerary.",
                },
            )
        return FinalAnswer(response="Task created")


@pytest.mark.anyio
async def test_agent_creates_sqlite_task_through_tool_chain(
    tmp_path,
):
    database_path = tmp_path / "task.db"
    service = TaskService(
        SQLiteTaskStore(database_path)
    )
    registry = ToolRegistry()
    registry.register(CreateTaskTool(service))
    provider = ExecutorToolProvider(
        ToolExecutor(registry)
    )
    reasoner = CreateTaskReasoner()
    controller = AgentController(
        AgentLoop(reasoner, provider)
    )

    response = await controller.run(
        user_id="user-1",
        conversation_id="conversation-1",
        message="Create a trip task",
    )

    assert response == "Task created"
    final_state = reasoner.states[-1]
    assert final_state.tool_calls[0].arguments == {
        "title": "Plan a trip",
        "description": "Create an itinerary.",
    }
    result = final_state.tool_results[0].result
    assert isinstance(result, dict)
    assert result["user_id"] == "user-1"
    json.dumps(result)

    tasks = service.list_tasks("user-1")
    assert len(tasks) == 1
    assert tasks[0].task_id == result["task_id"]
    second_store = SQLiteTaskStore(database_path)
    assert (
        second_store.get(tasks[0].task_id)
        == tasks[0]
    )
    assert get_tool_execution_context() is None


def test_runtime_uses_one_registry_for_task_discovery_and_execution(
    tmp_path,
    monkeypatch,
):
    monkeypatch.setenv(
        "TASK_DATABASE_PATH",
        str(tmp_path / "task.db"),
    )

    runtime = build_runtime()
    discovery = runtime.orchestrator.tool_definitions
    provider = (
        runtime
        .agent_controller
        .agent_loop
        .tool_provider
    )
    execution_registry = provider.executor.registry

    assert discovery.__self__ is execution_registry
    assert {
        definition.name
        for definition in discovery()
    } >= {
        "create_task",
        "list_tasks",
        "update_task_status",
    }
