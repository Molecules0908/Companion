import asyncio
import inspect
from dataclasses import FrozenInstanceError, fields
from datetime import datetime, timedelta, timezone

import pytest

from app.core.events import (
    ConversationTurnCompleted,
    ConversationTurnFailed,
    ConversationTurnStarted,
    Event,
    EventBus,
    EventHandler,
    InMemoryEventBus,
)


def make_started_event() -> ConversationTurnStarted:
    return ConversationTurnStarted(
        conversation_id="conversation-001",
        user_id="user-001",
        message="hello",
    )


def test_event_generates_unique_id_and_utc_timestamp():
    first = Event()
    second = Event()

    assert first.event_id
    assert first.event_id != second.event_id
    assert isinstance(first.occurred_at, datetime)
    assert first.occurred_at.tzinfo is timezone.utc
    assert first.occurred_at.utcoffset().total_seconds() == 0


def test_event_is_frozen():
    event = make_started_event()

    with pytest.raises(FrozenInstanceError):
        event.message = "changed"


def test_event_is_keyword_only():
    with pytest.raises(TypeError):
        Event("event-001", datetime.now(timezone.utc))


@pytest.mark.parametrize(
    "occurred_at",
    [
        datetime.now(),
        datetime.now(timezone(timedelta(hours=8))),
    ],
)
def test_event_rejects_timestamp_that_is_not_utc(occurred_at: datetime):
    with pytest.raises(ValueError, match="occurred_at must be UTC-aware"):
        Event(occurred_at=occurred_at)


def test_event_has_only_base_fields():
    assert [field.name for field in fields(Event)] == [
        "event_id",
        "occurred_at",
    ]


def test_event_contract_types_have_expected_shape():
    with pytest.raises(TypeError):
        EventBus()

    assert getattr(EventHandler, "_is_protocol", False) is True
    assert inspect.iscoroutinefunction(EventHandler.__call__)


def test_event_bus_does_not_expose_distributed_capabilities():
    bus = InMemoryEventBus()

    for capability in (
        "history",
        "replay",
        "retry",
        "delivery",
    ):
        assert not hasattr(bus, capability)


def test_conversation_turn_event_fields():
    started = make_started_event()
    completed = ConversationTurnCompleted(
        conversation_id="conversation-001",
        user_id="user-001",
        message="hello",
        response="hi",
    )
    failed = ConversationTurnFailed(
        conversation_id="conversation-001",
        user_id="user-001",
        message="hello",
        error_type="RuntimeError",
        error_message="failed",
    )

    assert started.conversation_id == "conversation-001"
    assert started.user_id == "user-001"
    assert started.message == "hello"
    assert completed.response == "hi"
    assert failed.error_type == "RuntimeError"
    assert failed.error_message == "failed"


@pytest.mark.anyio
async def test_subscribed_handler_receives_same_event():
    bus = InMemoryEventBus()
    received = []

    async def handler(event: ConversationTurnStarted) -> None:
        received.append(event)

    event = make_started_event()
    bus.subscribe(ConversationTurnStarted, handler)

    result = await bus.publish(event)

    assert result is None
    assert received == [event]
    assert received[0] is event


@pytest.mark.anyio
async def test_duplicate_subscribe_is_idempotent():
    bus = InMemoryEventBus()
    received = []

    async def handler(event: ConversationTurnStarted) -> None:
        received.append(event)

    bus.subscribe(ConversationTurnStarted, handler)
    bus.subscribe(ConversationTurnStarted, handler)

    await bus.publish(make_started_event())

    assert len(received) == 1


@pytest.mark.anyio
async def test_bound_method_subscription_is_idempotent():
    bus = InMemoryEventBus()

    class Listener:
        def __init__(self) -> None:
            self.received = []

        async def handle(
            self,
            event: ConversationTurnStarted,
        ) -> None:
            self.received.append(event)

    listener = Listener()
    bus.subscribe(ConversationTurnStarted, listener.handle)
    bus.subscribe(ConversationTurnStarted, listener.handle)

    await bus.publish(make_started_event())

    assert len(listener.received) == 1


@pytest.mark.anyio
async def test_unsubscribe_removes_handler_and_is_idempotent():
    bus = InMemoryEventBus()
    received = []

    async def handler(event: ConversationTurnStarted) -> None:
        received.append(event)

    bus.subscribe(ConversationTurnStarted, handler)
    bus.unsubscribe(ConversationTurnStarted, handler)
    bus.unsubscribe(ConversationTurnStarted, handler)

    await bus.publish(make_started_event())

    assert received == []


@pytest.mark.anyio
async def test_unsubscribe_removes_bound_method_handler():
    bus = InMemoryEventBus()

    class Listener:
        def __init__(self) -> None:
            self.received = []

        async def handle(
            self,
            event: ConversationTurnStarted,
        ) -> None:
            self.received.append(event)

    listener = Listener()
    bus.subscribe(ConversationTurnStarted, listener.handle)
    bus.unsubscribe(ConversationTurnStarted, listener.handle)

    await bus.publish(make_started_event())

    assert listener.received == []


@pytest.mark.anyio
async def test_publish_without_subscribers_returns_none():
    bus = InMemoryEventBus()

    result = await bus.publish(make_started_event())

    assert result is None


@pytest.mark.anyio
async def test_publish_matches_only_concrete_event_type():
    bus = InMemoryEventBus()
    received = []

    async def base_handler(event: Event) -> None:
        received.append(event)

    async def completed_handler(
        event: ConversationTurnCompleted,
    ) -> None:
        received.append(event)

    bus.subscribe(Event, base_handler)
    bus.subscribe(ConversationTurnCompleted, completed_handler)

    await bus.publish(make_started_event())

    assert received == []


@pytest.mark.anyio
async def test_publish_invokes_multiple_handlers():
    bus = InMemoryEventBus()
    received = []

    async def first(event: ConversationTurnStarted) -> None:
        received.append(("first", event))

    async def second(event: ConversationTurnStarted) -> None:
        received.append(("second", event))

    event = make_started_event()
    bus.subscribe(ConversationTurnStarted, first)
    bus.subscribe(ConversationTurnStarted, second)

    await bus.publish(event)

    assert set(received) == {
        ("first", event),
        ("second", event),
    }


@pytest.mark.anyio
async def test_publish_runs_handlers_concurrently():
    bus = InMemoryEventBus()
    first_started = asyncio.Event()
    second_started = asyncio.Event()

    async def first(event: ConversationTurnStarted) -> None:
        first_started.set()
        await second_started.wait()

    async def second(event: ConversationTurnStarted) -> None:
        second_started.set()
        await first_started.wait()

    bus.subscribe(ConversationTurnStarted, first)
    bus.subscribe(ConversationTurnStarted, second)

    await asyncio.wait_for(
        bus.publish(make_started_event()),
        timeout=1,
    )

    assert first_started.is_set()
    assert second_started.is_set()


@pytest.mark.anyio
async def test_publish_propagates_handler_exception():
    bus = InMemoryEventBus()
    error = RuntimeError("handler failed")

    async def handler(event: ConversationTurnStarted) -> None:
        raise error

    bus.subscribe(ConversationTurnStarted, handler)

    with pytest.raises(RuntimeError) as exc_info:
        await bus.publish(make_started_event())

    assert exc_info.value is error


@pytest.mark.anyio
async def test_publish_uses_snapshot_when_handler_subscribes():
    bus = InMemoryEventBus()
    received = []

    async def added_during_publish(
        event: ConversationTurnStarted,
    ) -> None:
        received.append("added")

    async def initial(event: ConversationTurnStarted) -> None:
        received.append("initial")
        bus.subscribe(
            ConversationTurnStarted,
            added_during_publish,
        )

    bus.subscribe(ConversationTurnStarted, initial)

    await bus.publish(make_started_event())
    assert received == ["initial"]

    await bus.publish(make_started_event())
    assert received == ["initial", "initial", "added"]


@pytest.mark.anyio
async def test_publish_uses_snapshot_when_handler_unsubscribes():
    bus = InMemoryEventBus()
    received = []

    async def removed_during_publish(
        event: ConversationTurnStarted,
    ) -> None:
        received.append("removed")

    async def initial(event: ConversationTurnStarted) -> None:
        received.append("initial")
        bus.unsubscribe(
            ConversationTurnStarted,
            removed_during_publish,
        )

    bus.subscribe(ConversationTurnStarted, initial)
    bus.subscribe(
        ConversationTurnStarted,
        removed_during_publish,
    )

    await bus.publish(make_started_event())
    assert set(received) == {"initial", "removed"}

    received.clear()
    await bus.publish(make_started_event())
    assert received == ["initial"]
