from typing import Protocol, runtime_checkable

from app.memory.models import Memory


@runtime_checkable
class MemoryRepository(Protocol):
    """Database-neutral persistence contract for Memory snapshots."""

    def save(self, memory: Memory) -> None: ...

    def get(self, memory_id: str) -> Memory | None: ...

    def search(
        self,
        query: str,
        *,
        user_id: str | None = None,
        limit: int = 10,
    ) -> list[Memory]: ...

    def delete(self, memory_id: str) -> bool: ...

