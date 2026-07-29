from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest

from app.core.memory import MemoryItem
from app.modules.memory.in_memory_store import (
    InMemoryMemoryStore,
)
from app.modules.memory.sqlite_store import SQLiteMemoryStore


@pytest.fixture(
    params=["memory", "sqlite"],
)
def store(request, tmp_path):
    if request.param == "memory":
        return InMemoryMemoryStore()
    return SQLiteMemoryStore(tmp_path / "memory.db")


def make_memory(
    user_id: str,
    key: str,
    value: str,
    created_at: datetime,
) -> MemoryItem:
    return MemoryItem(
        user_id=user_id,
        key=key,
        value=value,
        category="profile",
        created_at=created_at,
        updated_at=created_at,
    )


def test_store_saves_gets_and_updates(store):
    created_at = datetime.now(UTC)
    memory = make_memory(
        "user-a",
        "drink",
        "tea",
        created_at,
    )
    store.save(memory)
    updated = replace(
        memory,
        value="coffee",
        updated_at=created_at + timedelta(seconds=1),
    )

    store.update(updated)

    assert store.get(memory.memory_id) == updated
    with pytest.raises(KeyError, match="missing"):
        store.update(
            replace(updated, memory_id="missing")
        )


def test_store_lists_only_user_in_created_desc_order(store):
    now = datetime.now(UTC)
    older = make_memory(
        "user-a",
        "older",
        "one",
        now - timedelta(minutes=1),
    )
    other = make_memory("user-b", "secret", "two", now)
    newer = make_memory("user-a", "newer", "three", now)
    for memory in (older, other, newer):
        store.save(memory)

    assert store.list_by_user("user-a") == [newer, older]
    assert store.list_by_user("missing") == []


def test_store_uses_memory_id_for_stable_equal_time_order(store):
    created_at = datetime.now(UTC)
    first = replace(
        make_memory(
            "user-a",
            "first",
            "one",
            created_at,
        ),
        memory_id="memory-a",
    )
    second = replace(
        make_memory(
            "user-a",
            "second",
            "two",
            created_at,
        ),
        memory_id="memory-b",
    )
    store.save(first)
    store.save(second)

    assert store.list_by_user("user-a") == [second, first]


def test_store_finds_newest_duplicate_key_per_user(store):
    now = datetime.now(UTC)
    older = make_memory(
        "user-a",
        "preference",
        "old",
        now - timedelta(minutes=1),
    )
    newer = make_memory(
        "user-a",
        "preference",
        "new",
        now,
    )
    other = make_memory(
        "user-b",
        "preference",
        "private",
        now + timedelta(minutes=1),
    )
    for memory in (older, newer, other):
        store.save(memory)

    assert store.find("user-a", "preference") == newer
    assert store.find("user-b", "preference") == other
    assert store.find("user-a", "missing") is None
    assert store.get("missing") is None


def test_sqlite_store_recovers_across_instances_with_utc_times(
    tmp_path,
):
    path = tmp_path / "memory.db"
    created_at = datetime.now(UTC)
    memory = make_memory(
        "user-a",
        "timezone",
        "UTC",
        created_at,
    )
    SQLiteMemoryStore(path).save(memory)

    restored = SQLiteMemoryStore(path).get(memory.memory_id)

    assert restored == memory
    assert restored is not None
    assert restored.created_at.tzinfo is UTC
    assert restored.updated_at.tzinfo is UTC
