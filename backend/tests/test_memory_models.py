from dataclasses import FrozenInstanceError
from datetime import UTC
from uuid import UUID

import pytest

from app.core.memory import MemoryItem


def test_memory_item_defaults_are_uuid_and_utc():
    memory = MemoryItem(
        user_id="user-1",
        key="preference",
        value="likes tea",
        category="profile",
    )

    assert UUID(memory.memory_id).version == 4
    assert memory.created_at.tzinfo is UTC
    assert memory.updated_at.tzinfo is UTC


def test_memory_item_is_frozen_and_keyword_only():
    memory = MemoryItem(
        user_id="user-1",
        key="preference",
        value="likes tea",
        category="profile",
    )

    with pytest.raises(FrozenInstanceError):
        memory.value = "likes coffee"
    with pytest.raises(TypeError):
        MemoryItem("user-1", "key", "value", "category")
