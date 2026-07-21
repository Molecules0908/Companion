from dataclasses import FrozenInstanceError, fields
from datetime import datetime, timezone
from uuid import UUID

import pytest

from app.modules.memory.record import MemoryRecord


def test_memory_record_generates_id_and_utc_timestamp():
    record = MemoryRecord(
        user_id="user-001",
        content="User likes AI",
        source="manual",
        conversation_id=None,
    )

    assert str(UUID(record.memory_id)) == record.memory_id
    assert isinstance(record.created_at, datetime)
    assert record.created_at.tzinfo is timezone.utc
    assert record.created_at.utcoffset().total_seconds() == 0


def test_memory_record_preserves_all_fields():
    created_at = datetime(
        2026,
        7,
        20,
        tzinfo=timezone.utc,
    )
    record = MemoryRecord(
        memory_id="memory-001",
        user_id="user-001",
        content="User likes AI",
        created_at=created_at,
        source="conversation_turn",
        conversation_id="conversation-001",
    )

    assert record.memory_id == "memory-001"
    assert record.user_id == "user-001"
    assert record.content == "User likes AI"
    assert record.created_at is created_at
    assert record.source == "conversation_turn"
    assert record.conversation_id == "conversation-001"


def test_memory_record_has_exact_fields():
    assert [field.name for field in fields(MemoryRecord)] == [
        "memory_id",
        "user_id",
        "content",
        "created_at",
        "source",
        "conversation_id",
    ]


def test_memory_record_is_frozen():
    record = MemoryRecord(
        user_id="user-001",
        content="User likes AI",
        source="manual",
        conversation_id=None,
    )

    with pytest.raises(FrozenInstanceError):
        record.content = "changed"


def test_memory_record_is_keyword_only():
    with pytest.raises(TypeError):
        MemoryRecord(
            "memory-001",
            "user-001",
            "User likes AI",
            datetime.now(timezone.utc),
            "manual",
            None,
        )
