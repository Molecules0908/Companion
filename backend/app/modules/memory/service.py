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
        content: str,
    ) -> None:
        """
        Store a memory.
        """
        self.store.save(content)

    def recall(
        self,
        keyword: str,
    ) -> list[str]:
        """
        Retrieve related memories.
        """
        return self.store.search(keyword)