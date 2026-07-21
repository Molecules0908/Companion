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

        Results are isolated by user and converted
        to the core contract's string representation.
        """

        records = self.service.recall(
            user_id=user_id,
            query=query,
        )

        return [
            record.content
            for record in records
        ]
