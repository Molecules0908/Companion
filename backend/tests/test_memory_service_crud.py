from datetime import UTC, datetime

import pytest

from app.core.memory import MemoryItem
from app.modules.memory.service import MemoryService


class FakeMemoryStore:
    def __init__(self) -> None:
        self.items: dict[str, MemoryItem] = {}
        self.updated: list[MemoryItem] = []

    def save(self, memory: MemoryItem) -> None:
        self.items[memory.memory_id] = memory

    def get(self, memory_id: str) -> MemoryItem | None:
        return self.items.get(memory_id)

    def list_by_user(
        self,
        user_id: str,
    ) -> list[MemoryItem]:
        return sorted(
            (
                memory
                for memory in self.items.values()
                if memory.user_id == user_id
            ),
            key=lambda memory: memory.created_at,
            reverse=True,
        )

    def find(
        self,
        user_id: str,
        key: str,
    ) -> MemoryItem | None:
        matches = [
            memory
            for memory in self.items.values()
            if memory.user_id == user_id
            and memory.key == key
        ]
        return max(
            matches,
            key=lambda memory: memory.created_at,
            default=None,
        )

    def update(self, memory: MemoryItem) -> None:
        if memory.memory_id not in self.items:
            raise KeyError(memory.memory_id)
        self.items[memory.memory_id] = memory
        self.updated.append(memory)


def test_service_crud_uses_store_contract():
    store = FakeMemoryStore()
    service = MemoryService(store)

    created = service.create_memory(
        "user-a",
        "drink",
        "tea",
        "profile",
    )

    assert store.items[created.memory_id] is created
    assert service.get_memory(created.memory_id) is created
    assert service.list_memories("user-a") == [created]
    assert service.list_memories("user-b") == []
    assert service.find_memory("user-a", "drink") is created
    assert service.find_memory("user-b", "drink") is None


def test_service_update_creates_new_protected_snapshot():
    store = FakeMemoryStore()
    service = MemoryService(store)
    original = MemoryItem(
        user_id="user-a",
        key="drink",
        value="tea",
        category="profile",
        created_at=datetime(2026, 1, 1, tzinfo=UTC),
        updated_at=datetime(2026, 1, 1, tzinfo=UTC),
    )
    store.save(original)

    updated = service.update_memory(
        original.memory_id,
        "coffee",
        "preference",
    )

    assert updated is not original
    assert updated.memory_id == original.memory_id
    assert updated.user_id == original.user_id
    assert updated.key == original.key
    assert updated.created_at == original.created_at
    assert updated.value == "coffee"
    assert updated.category == "preference"
    assert updated.updated_at > original.updated_at
    assert store.updated == [updated]


def test_service_missing_get_and_update_raise_key_error():
    service = MemoryService(FakeMemoryStore())

    with pytest.raises(KeyError, match="missing"):
        service.get_memory("missing")
    with pytest.raises(KeyError, match="missing"):
        service.update_memory(
            "missing",
            "value",
            "category",
        )
    assert service.find_memory("user-a", "missing") is None


def test_remember_uses_memory_id_as_key_and_general_category():
    service = MemoryService(FakeMemoryStore())

    memory = service.remember("likes tea")

    assert memory.user_id == "default"
    assert memory.key == memory.memory_id
    assert memory.value == "likes tea"
    assert memory.category == "general"
    assert memory.created_at.tzinfo is UTC


def test_recall_matches_key_or_value_for_only_current_user():
    store = FakeMemoryStore()
    service = MemoryService(store)
    service.create_memory(
        "user-a",
        "FavoriteDrink",
        "Tea",
        "profile",
    )
    service.create_memory(
        "user-a",
        "note",
        "Likes ARTIFICIAL Intelligence",
        "general",
    )
    service.create_memory(
        "user-b",
        "FavoriteDrink",
        "private tea",
        "profile",
    )
    service.remember("default tea")

    assert service.recall("drink", user_id="user-a") == [
        "Tea"
    ]
    assert service.recall("artificial", user_id="user-a") == [
        "Likes ARTIFICIAL Intelligence"
    ]
    assert service.recall("tea", user_id="user-b") == [
        "private tea"
    ]
    assert service.recall("tea", user_id="missing") == []
    assert service.recall("tea") == ["default tea"]


def test_recall_preserves_created_at_desc_order():
    store = FakeMemoryStore()
    service = MemoryService(store)
    older = MemoryItem(
        user_id="user-a",
        key="older",
        value="match older",
        category="general",
        created_at=datetime(2026, 1, 1, tzinfo=UTC),
        updated_at=datetime(2026, 1, 1, tzinfo=UTC),
    )
    newer = MemoryItem(
        user_id="user-a",
        key="newer",
        value="match newer",
        category="general",
        created_at=datetime(2026, 1, 2, tzinfo=UTC),
        updated_at=datetime(2026, 1, 2, tzinfo=UTC),
    )
    store.save(older)
    store.save(newer)

    assert service.recall("match", user_id="user-a") == [
        "match newer",
        "match older",
    ]
