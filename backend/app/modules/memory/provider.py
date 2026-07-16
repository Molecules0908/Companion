from app.core.contracts.memory import MemoryProvider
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

        Current v0.1 implementation does not
        separate users yet.
        """

        return self.service.recall(query)