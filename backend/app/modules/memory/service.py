from dataclasses import replace
from datetime import UTC, datetime

from app.core.memory import MemoryItem
from app.modules.memory.store import MemoryStore


class MemoryService:
    """Business operations for persistent user memories."""

    def __init__(self, store: MemoryStore) -> None:
        self.store = store

    def create_memory(
        self,
        user_id: str,
        key: str,
        value: str,
        category: str,
    ) -> MemoryItem:
        memory = MemoryItem(
            user_id=user_id,
            key=key,
            value=value,
            category=category,
        )
        self.store.save(memory)
        return memory

    def get_memory(self, memory_id: str) -> MemoryItem:
        memory = self.store.get(memory_id)
        if memory is None:
            raise KeyError(memory_id)
        return memory

    def list_memories(
        self,
        user_id: str,
    ) -> list[MemoryItem]:
        return self.store.list_by_user(user_id)

    def find_memory(
        self,
        user_id: str,
        key: str,
    ) -> MemoryItem | None:
        return self.store.find(user_id, key)

    def update_memory(
        self,
        memory_id: str,
        value: str,
        category: str,
    ) -> MemoryItem:
        memory = self.get_memory(memory_id)
        updated = replace(
            memory,
            value=value,
            category=category,
            updated_at=datetime.now(UTC),
        )
        self.store.update(updated)
        return updated

    def remember(
        self,
        content: str,
        user_id: str = "default",
    ) -> MemoryItem:
        memory = MemoryItem(
            user_id=user_id,
            key="",
            value=content,
            category="general",
        )
        memory = replace(memory, key=memory.memory_id)
        self.store.save(memory)
        return memory

    def recall(
        self,
        keyword: str,
        user_id: str = "default",
    ) -> list[str]:
        normalized = keyword.casefold()
        return [
            memory.value
            for memory in self.store.list_by_user(user_id)
            if normalized in memory.key.casefold()
            or normalized in memory.value.casefold()
        ]
