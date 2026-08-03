from collections.abc import Mapping
from typing import Any

from app.memory.models import Memory
from app.memory.repository import MemoryRepository
from app.memory.types import MemoryType


class MemoryService:
    """Application operations for creating and retrieving memories."""

    def __init__(self, repository: MemoryRepository) -> None:
        self.repository = repository
        self.store = repository

    def create_memory(
        self,
        *,
        type: MemoryType | None = None,
        content: str | None = None,
        importance: float = 0.5,
        metadata: Mapping[str, Any] | None = None,
        user_id: str | None = None,
        key: str | None = None,
        value: str | None = None,
        category: str | None = None,
    ) -> Memory:
        values = dict(metadata or {})
        if user_id is not None:
            values["user_id"] = user_id
        if key is not None:
            values["key"] = key
        if category is not None:
            values["category"] = category
        resolved_type = type or self._type_from_category(category)
        resolved_content = content if content is not None else value
        memory = Memory(
            type=resolved_type,
            content=resolved_content,  # type: ignore[arg-type]
            importance=importance,
            metadata=values,
        )
        self.repository.save(memory)
        return memory

    def save_memory(self, memory: Memory) -> Memory:
        self.repository.save(memory)
        return memory

    def get_memory(self, memory_id: str) -> Memory | None:
        return self.repository.get(memory_id)

    def search_memories(
        self,
        query: str,
        *,
        user_id: str | None = None,
        limit: int = 10,
    ) -> list[Memory]:
        return self.repository.search(
            query,
            user_id=user_id,
            limit=limit,
        )

    def delete_memory(self, memory_id: str) -> bool:
        return self.repository.delete(memory_id)

    def list_memories(self, user_id: str) -> list[Memory]:
        return self.search_memories("", user_id=user_id, limit=100)

    def remember(
        self,
        content: str,
        user_id: str = "default",
    ) -> Memory:
        return self.create_memory(
            type=MemoryType.FACT,
            content=content,
            metadata={"compatibility_format": "plain"},
            user_id=user_id,
        )

    def recall(
        self,
        keyword: str,
        user_id: str = "default",
    ) -> list[str]:
        return [
            memory.content
            for memory in self.search_memories(
                keyword,
                user_id=user_id,
                limit=100,
            )
        ]

    @staticmethod
    def _type_from_category(category: str | None) -> MemoryType:
        mapping = {
            "preference": MemoryType.PREFERENCE,
            "experience": MemoryType.EXPERIENCE,
            "relationship": MemoryType.RELATIONSHIP,
            "instruction": MemoryType.INSTRUCTION,
        }
        return mapping.get(category or "", MemoryType.FACT)
