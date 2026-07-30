from typing import Protocol

from app.core.memory import MemoryItem


class MemoryStore(Protocol):
    """Persistence contract for immutable MemoryItem snapshots."""

    def save(self, memory: MemoryItem) -> None: ...

    def get(self, memory_id: str) -> MemoryItem | None: ...

    def list_by_user(
        self,
        user_id: str,
    ) -> list[MemoryItem]: ...

    def find(
        self,
        user_id: str,
        key: str,
    ) -> MemoryItem | None: ...

    def update(self, memory: MemoryItem) -> None: ...

    def delete(self, memory_id: str) -> None: ...
