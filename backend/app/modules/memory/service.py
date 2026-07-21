from app.modules.memory.record import MemoryRecord
from app.modules.memory.store import MemoryStore


class MemoryService:
    """
    Memory business service.

    The orchestrator should interact with
    memory through this layer.
    """

    def __init__(
        self,
        store: MemoryStore,
    ):
        self.store = store

    def remember(
        self,
        record: MemoryRecord,
    ) -> None:
        """
        Store a memory.
        """
        self.store.save(record)

    def recall(
        self,
        user_id: str,
        query: str,
        limit: int = 5,
    ) -> list[MemoryRecord]:
        """
        Retrieve related memories.
        """
        return self.store.search(
            user_id=user_id,
            query=query,
            limit=limit,
        )
