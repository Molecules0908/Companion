from app.modules.memory.record import MemoryRecord


class MemoryStore:
    """
    Simple in-memory storage.

    This implementation keeps records in process memory.
    It can be replaced by persistent storage later.
    """

    def __init__(self):
        self.items: list[MemoryRecord] = []

    def save(
        self,
        record: MemoryRecord,
    ) -> None:
        """
        Save a memory item.
        """
        self.items.append(record)

    def search(
        self,
        user_id: str,
        query: str,
        limit: int,
    ) -> list[MemoryRecord]:
        """
        Search one user's memories by keyword.
        """
        return [
            record
            for record in self.items
            if record.user_id == user_id
            and query.lower() in record.content.lower()
        ][:max(limit, 0)]

    def clear(
        self,
        user_id: str,
    ) -> None:
        """
        Remove all memories for one user.
        """
        self.items = [
            record
            for record in self.items
            if record.user_id != user_id
        ]
