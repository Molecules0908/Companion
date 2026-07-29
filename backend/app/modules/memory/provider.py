from app.core.contracts.memory import MemoryProvider
from app.core.memory import MemoryItem
from app.modules.memory.service import MemoryService


class InMemoryMemoryProvider(MemoryProvider):
    """
    Adapter between MemoryProvider contract
    and MemoryService implementation.
    """

    def __init__(
        self,
        service: MemoryService,
    ):
        self.service = service

    async def retrieve(
        self,
        user_id: str,
        query: str,
    ) -> list[str]:
        """
        Retrieve memories for orchestrator.

        User identity is supplied by the system call context.
        """

        return self.service.recall(
            query,
            user_id=user_id,
        )

    async def retrieve_all(
        self,
        user_id: str,
    ) -> list[str]:
        """Return every Memory snapshot for the current user."""

        return [
            self._format_memory(memory)
            for memory in self.service.list_memories(user_id)
        ]

    @staticmethod
    def _format_memory(memory: MemoryItem) -> str:
        if memory.key == memory.memory_id:
            return memory.value
        return f"{memory.key}: {memory.value}"
