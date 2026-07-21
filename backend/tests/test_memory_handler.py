import pytest

from app.core.events import (
    ConversationTurnCompleted,
    InMemoryEventBus,
)
from app.modules.memory.handler import ConversationTurnCompletedHandler
from app.modules.memory.service import MemoryService
from app.modules.memory.store import MemoryStore


def make_event() -> ConversationTurnCompleted:
    return ConversationTurnCompleted(
        conversation_id="conversation-001",
        user_id="user-001",
        message="I like astronomy",
        response="The night sky is fascinating.",
    )


@pytest.mark.anyio
async def test_completed_handler_saves_full_conversation_turn():
    service = MemoryService(MemoryStore())
    handler = ConversationTurnCompletedHandler(service)

    await handler(make_event())

    records = service.recall(
        user_id="user-001",
        query="astronomy",
        limit=10,
    )
    assert len(records) == 1
    assert records[0].content == (
        "User: I like astronomy\n"
        "Assistant: The night sky is fascinating."
    )
    assert records[0].source == "conversation_turn"
    assert records[0].conversation_id == "conversation-001"
    assert records[0].user_id == "user-001"


@pytest.mark.anyio
async def test_event_bus_triggers_completed_handler():
    service = MemoryService(MemoryStore())
    handler = ConversationTurnCompletedHandler(service)
    event_bus = InMemoryEventBus()
    event_bus.subscribe(
        ConversationTurnCompleted,
        handler,
    )

    await event_bus.publish(make_event())

    records = service.recall(
        user_id="user-001",
        query="night sky",
        limit=10,
    )
    assert len(records) == 1
    assert records[0].conversation_id == "conversation-001"
