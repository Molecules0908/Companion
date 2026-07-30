from dataclasses import replace
from datetime import UTC, datetime
import re

from app.core.memory import MemoryItem, MemoryType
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
        memory_type: MemoryType = MemoryType.LONG_TERM,
        importance: float = 0.5,
    ) -> MemoryItem:
        self._ensure_safe(key, value)
        memory = MemoryItem(
            user_id=user_id,
            key=key,
            value=value,
            category=category,
            memory_type=memory_type,
            importance=importance,
        )
        self.store.save(memory)
        return memory

    def get_memory(
        self,
        memory_id: str,
        *,
        user_id: str | None = None,
    ) -> MemoryItem:
        memory = self.store.get(memory_id)
        if memory is None or (
            user_id is not None
            and memory.user_id != user_id
        ):
            raise KeyError(memory_id)
        return memory

    def list_memories(
        self,
        user_id: str,
    ) -> list[MemoryItem]:
        return self.store.list_by_user(user_id)

    def get_memories(
        self,
        user_id: str,
        memory_type: MemoryType | None = None,
    ) -> list[MemoryItem]:
        """Return user-isolated memories, optionally by scope."""

        memories = self.list_memories(user_id)
        if memory_type is None:
            return memories
        return [
            memory
            for memory in memories
            if memory.memory_type is memory_type
        ]

    def search_memories(
        self,
        user_id: str,
        query: str,
        limit: int = 5,
    ) -> list[MemoryItem]:
        """Perform deterministic lexical search for one user."""

        if limit <= 0:
            return []
        terms = list(
            dict.fromkeys(query.strip().casefold().split())
        )
        memories = self.list_memories(user_id)
        if not terms:
            return list(memories[:limit])

        scored: list[tuple[int, MemoryItem]] = []
        for memory in memories:
            searchable = " ".join(
                (memory.key, memory.value, memory.category)
            ).casefold()
            score = sum(searchable.count(term) for term in terms)
            if score > 0:
                scored.append((score, memory))
        scored.sort(
            key=lambda item: (
                item[0],
                item[1].importance,
                item[1].created_at,
                item[1].memory_id,
            ),
            reverse=True,
        )
        return [memory for _, memory in scored[:limit]]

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
        *,
        memory_type: MemoryType | None = None,
        importance: float | None = None,
        user_id: str | None = None,
    ) -> MemoryItem:
        memory = self.get_memory(
            memory_id,
            user_id=user_id,
        )
        self._ensure_safe(memory.key, value)
        updated = replace(
            memory,
            value=value,
            category=category,
            memory_type=(
                memory.memory_type
                if memory_type is None
                else memory_type
            ),
            importance=(
                memory.importance
                if importance is None
                else importance
            ),
            updated_at=datetime.now(UTC),
        )
        self.store.update(updated)
        return updated

    def delete_memory(
        self,
        memory_id: str,
        *,
        user_id: str | None = None,
    ) -> None:
        self.get_memory(memory_id, user_id=user_id)
        self.store.delete(memory_id)

    def remember(
        self,
        content: str,
        user_id: str = "default",
    ) -> MemoryItem:
        self._ensure_safe("", content)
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

    @staticmethod
    def _ensure_safe(key: str, content: str) -> None:
        candidate = f"{key}\n{content}"
        patterns = (
            r"(?i)\bpassword(?:\s+is|\s*[:=])\s*\S+",
            r"(?i)\b(?:api[_ -]?key|access[_ -]?token)"
            r"(?:\s+is|\s*[:=]|\s+)\s*\S+",
            r"(?i)\bbearer\s+\S+",
            r"(?i)\b(?:secret[_ -]?key|client[_ -]?secret)"
            r"(?:\s+is|\s*[:=]|\s+)\s*\S+",
        )
        if any(re.search(pattern, candidate) for pattern in patterns):
            raise ValueError(
                "Sensitive authentication information "
                "cannot be stored in memory"
            )
