from app.core.memory import MemoryItem


class InMemoryMemoryStore:
    """In-memory MemoryStore implementation for tests and fakes."""

    def __init__(self) -> None:
        self.items: list[MemoryItem] = []

    def save(self, memory: MemoryItem) -> None:
        self.items.append(memory)

    def get(self, memory_id: str) -> MemoryItem | None:
        return next(
            (
                memory
                for memory in self.items
                if memory.memory_id == memory_id
            ),
            None,
        )

    def list_by_user(
        self,
        user_id: str,
    ) -> list[MemoryItem]:
        return sorted(
            (
                memory
                for memory in self.items
                if memory.user_id == user_id
            ),
            key=lambda memory: (
                memory.created_at,
                memory.memory_id,
            ),
            reverse=True,
        )

    def find(
        self,
        user_id: str,
        key: str,
    ) -> MemoryItem | None:
        matches = [
            memory
            for memory in self.items
            if memory.user_id == user_id
            and memory.key == key
        ]
        return (
            max(
                matches,
                key=lambda memory: memory.created_at,
            )
            if matches
            else None
        )

    def update(self, memory: MemoryItem) -> None:
        for index, current in enumerate(self.items):
            if current.memory_id == memory.memory_id:
                self.items[index] = memory
                return
        raise KeyError(memory.memory_id)

    def delete(self, memory_id: str) -> None:
        for index, memory in enumerate(self.items):
            if memory.memory_id == memory_id:
                del self.items[index]
                return
        raise KeyError(memory_id)
