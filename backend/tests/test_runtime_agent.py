import logging

import pytest

from app.core.context.conversation_context import ConversationContext
from app.core.events import (
    ConversationTurnCompleted,
    ConversationTurnFailed,
    ConversationTurnStarted,
    InMemoryEventBus,
)
from app.core.runtime.builder import build_runtime
from app.core.runtime.runtime import CompanionRuntime
from app.core.tools.provider import ExecutorToolProvider
from app.plugins.tools.calculator import CalculatorTool
from app.plugins.tools.task import (
    CreateTaskTool,
    CreateTaskStepTool,
    ListTasksTool,
    ListTaskStepsTool,
    UpdateTaskStatusTool,
)
from app.modules.task.service import TaskService


class RecordingOrchestrator:
    def __init__(self) -> None:
        self.contexts: list[ConversationContext] = []

    async def handle(
        self,
        context: ConversationContext,
    ) -> str:
        self.contexts.append(context)
        return "ordinary response"


class RecordingController:
    def __init__(
        self,
        response: str = "agent response",
        error: Exception | None = None,
    ) -> None:
        self.response = response
        self.error = error
        self.calls: list[dict[str, str]] = []

    async def run(
        self,
        *,
        user_id: str,
        conversation_id: str,
        message: str,
    ) -> str:
        self.calls.append(
            {
                "user_id": user_id,
                "conversation_id": conversation_id,
                "message": message,
            }
        )
        if self.error is not None:
            raise self.error
        return self.response


def subscribe_to_turn_events(
    event_bus: InMemoryEventBus,
    events: list,
) -> None:
    async def record(event) -> None:
        events.append(event)

    event_bus.subscribe(ConversationTurnStarted, record)
    event_bus.subscribe(ConversationTurnCompleted, record)
    event_bus.subscribe(ConversationTurnFailed, record)


@pytest.mark.anyio
async def test_chat_does_not_enter_agent_controller():
    orchestrator = RecordingOrchestrator()
    controller = RecordingController()
    runtime = CompanionRuntime(
        orchestrator=orchestrator,
        event_bus=InMemoryEventBus(),
        agent_controller=controller,
    )

    result = await runtime.chat("user-1", "Hello")

    assert result == "ordinary response"
    assert len(orchestrator.contexts) == 1
    assert controller.calls == []


@pytest.mark.anyio
async def test_agent_chat_calls_controller_and_publishes_lifecycle():
    event_bus = InMemoryEventBus()
    events = []
    subscribe_to_turn_events(event_bus, events)
    controller = RecordingController()
    runtime = CompanionRuntime(
        orchestrator=RecordingOrchestrator(),
        event_bus=event_bus,
        agent_controller=controller,
    )

    result = await runtime.agent_chat("user-1", "Use a tool")

    assert result == "agent response"
    assert [type(event) for event in events] == [
        ConversationTurnStarted,
        ConversationTurnCompleted,
    ]
    conversation_id = events[0].conversation_id
    assert controller.calls == [
        {
            "user_id": "user-1",
            "conversation_id": conversation_id,
            "message": "Use a tool",
        }
    ]
    assert events[1].conversation_id == conversation_id
    assert events[1].response == "agent response"


@pytest.mark.anyio
async def test_agent_exception_publishes_failed_and_propagates():
    event_bus = InMemoryEventBus()
    events = []
    subscribe_to_turn_events(event_bus, events)
    error = RuntimeError("agent failed")
    runtime = CompanionRuntime(
        orchestrator=RecordingOrchestrator(),
        event_bus=event_bus,
        agent_controller=RecordingController(error=error),
    )

    with pytest.raises(RuntimeError) as exc_info:
        await runtime.agent_chat("user-1", "Use a tool")

    assert exc_info.value is error
    assert [type(event) for event in events] == [
        ConversationTurnStarted,
        ConversationTurnFailed,
    ]
    assert events[0].conversation_id == events[1].conversation_id
    assert events[1].error_type == "RuntimeError"
    assert events[1].error_message == "agent failed"


@pytest.mark.anyio
async def test_notification_exception_does_not_affect_agent_chat(
    caplog,
):
    event_bus = InMemoryEventBus()

    async def failing_handler(event) -> None:
        raise RuntimeError("notification failed")

    event_bus.subscribe(ConversationTurnStarted, failing_handler)
    event_bus.subscribe(ConversationTurnCompleted, failing_handler)
    runtime = CompanionRuntime(
        orchestrator=RecordingOrchestrator(),
        event_bus=event_bus,
        agent_controller=RecordingController(),
    )

    with caplog.at_level(logging.ERROR):
        result = await runtime.agent_chat(
            "user-1",
            "Use a tool",
        )

    assert result == "agent response"
    assert [
        record.message
        for record in caplog.records
        if record.message == "Event notification failed"
    ] == [
        "Event notification failed",
        "Event notification failed",
    ]


@pytest.mark.anyio
async def test_agent_chat_requires_configured_controller():
    runtime = CompanionRuntime(
        orchestrator=RecordingOrchestrator(),
        event_bus=InMemoryEventBus(),
    )

    with pytest.raises(RuntimeError) as exc_info:
        await runtime.agent_chat("user-1", "Use a tool")

    assert str(exc_info.value) == (
        "AgentController is not configured"
    )


def test_builder_wires_agent_controller_with_shared_orchestrator(
    monkeypatch,
):
    monkeypatch.setenv("LLM_PROVIDER", "mock")

    runtime = build_runtime()

    agent_loop = runtime.agent_controller.agent_loop
    assert agent_loop.orchestrator is runtime.orchestrator
    assert isinstance(
        agent_loop.tool_provider,
        ExecutorToolProvider,
    )
    registry = agent_loop.tool_provider.executor.registry
    definition_source = runtime.orchestrator.tool_definitions
    assert definition_source.__self__ is registry
    assert isinstance(
        registry.get("calculator"),
        CalculatorTool,
    )
    assert [
        definition.name
        for definition in definition_source()
    ] == [
        "calculator",
        "create_task",
        "create_task_step",
        "list_task_steps",
        "list_tasks",
        "update_task_status",
    ]
    assert isinstance(
        registry.get("create_task"),
        CreateTaskTool,
    )
    assert isinstance(
        registry.get("list_tasks"),
        ListTasksTool,
    )
    assert isinstance(
        registry.get("update_task_status"),
        UpdateTaskStatusTool,
    )
    assert isinstance(
        registry.get("create_task_step"),
        CreateTaskStepTool,
    )
    assert isinstance(
        registry.get("list_task_steps"),
        ListTaskStepsTool,
    )
    assert isinstance(
        runtime.orchestrator.task_service,
        TaskService,
    )
