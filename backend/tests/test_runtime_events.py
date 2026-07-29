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


class SuccessfulOrchestrator:
    def __init__(self) -> None:
        self.contexts = []

    async def handle(
        self,
        context: ConversationContext,
    ) -> str:
        self.contexts.append(context)
        return "response"


class FailingOrchestrator:
    def __init__(self, error: Exception) -> None:
        self.error = error

    async def handle(
        self,
        context: ConversationContext,
    ) -> str:
        raise self.error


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
async def test_runtime_publishes_started_then_completed():
    event_bus = InMemoryEventBus()
    events = []
    subscribe_to_turn_events(event_bus, events)
    runtime = CompanionRuntime(
        orchestrator=SuccessfulOrchestrator(),
        event_bus=event_bus,
    )

    result = await runtime.chat(
        user_id="user-001",
        message="hello",
    )

    assert result == "response"
    assert [type(event) for event in events] == [
        ConversationTurnStarted,
        ConversationTurnCompleted,
    ]
    assert events[0].conversation_id == events[1].conversation_id
    assert events[0].user_id == "user-001"
    assert events[0].message == "hello"
    assert events[1].response == "response"


@pytest.mark.anyio
async def test_runtime_publishes_started_then_failed_and_reraises():
    event_bus = InMemoryEventBus()
    events = []
    subscribe_to_turn_events(event_bus, events)
    error = RuntimeError("orchestrator failed")
    runtime = CompanionRuntime(
        orchestrator=FailingOrchestrator(error),
        event_bus=event_bus,
    )

    with pytest.raises(RuntimeError) as exc_info:
        await runtime.chat(
            user_id="user-001",
            message="hello",
        )

    assert exc_info.value is error
    assert [type(event) for event in events] == [
        ConversationTurnStarted,
        ConversationTurnFailed,
    ]
    assert events[0].conversation_id == events[1].conversation_id
    assert events[1].error_type == "RuntimeError"
    assert events[1].error_message == "orchestrator failed"


@pytest.mark.anyio
async def test_notification_handler_exception_does_not_affect_chat(
    caplog,
):
    event_bus = InMemoryEventBus()

    async def failing_handler(event) -> None:
        raise RuntimeError("notification failed")

    event_bus.subscribe(ConversationTurnStarted, failing_handler)
    event_bus.subscribe(ConversationTurnCompleted, failing_handler)
    runtime = CompanionRuntime(
        orchestrator=SuccessfulOrchestrator(),
        event_bus=event_bus,
    )

    with caplog.at_level(logging.ERROR):
        result = await runtime.chat(
            user_id="user-001",
            message="hello",
        )

    assert result == "response"
    assert [
        record.message
        for record in caplog.records
        if record.message == "Event notification failed"
    ] == [
        "Event notification failed",
        "Event notification failed",
    ]


@pytest.mark.anyio
async def test_failed_notification_does_not_replace_original_error():
    event_bus = InMemoryEventBus()
    original_error = RuntimeError("orchestrator failed")

    async def failing_handler(event) -> None:
        raise ValueError("notification failed")

    event_bus.subscribe(ConversationTurnFailed, failing_handler)
    runtime = CompanionRuntime(
        orchestrator=FailingOrchestrator(original_error),
        event_bus=event_bus,
    )

    with pytest.raises(RuntimeError) as exc_info:
        await runtime.chat(
            user_id="user-001",
            message="hello",
        )

    assert exc_info.value is original_error


@pytest.mark.anyio
async def test_notification_helper_does_not_catch_base_exception():
    class FatalNotification(BaseException):
        pass

    event_bus = InMemoryEventBus()

    async def fatal_handler(event) -> None:
        raise FatalNotification()

    event_bus.subscribe(ConversationTurnStarted, fatal_handler)
    runtime = CompanionRuntime(
        orchestrator=SuccessfulOrchestrator(),
        event_bus=event_bus,
    )

    with pytest.raises(FatalNotification):
        await runtime.chat(
            user_id="user-001",
            message="hello",
        )


@pytest.mark.anyio
async def test_runtime_without_subscribers_chats_normally():
    runtime = CompanionRuntime(
        orchestrator=SuccessfulOrchestrator(),
        event_bus=InMemoryEventBus(),
    )

    result = await runtime.chat(
        user_id="user-001",
        message="hello",
    )

    assert result == "response"


def test_builder_creates_and_injects_event_bus(monkeypatch):
    monkeypatch.setenv(
        "LLM_PROVIDER",
        "mock",
    )

    runtime = build_runtime()

    assert isinstance(
        runtime.event_bus,
        InMemoryEventBus,
    )
