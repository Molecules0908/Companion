from abc import ABC, abstractmethod


class MemoryProvider(ABC):
    """
    Abstract contract for memory retrieval.

    The orchestrator depends on this contract,
    not on a specific storage implementation.
    """

    @abstractmethod
    async def retrieve(
        self,
        user_id: str,
        query: str,
    ) -> list[str]:
        """
        Retrieve relevant memories.
        """
        pass

    async def retrieve_all(
        self,
        user_id: str,
    ) -> list[str]:
        """Retrieve all memories for one user.

        Delegating with an empty query preserves compatibility
        for existing providers and test doubles.
        """

        return await self.retrieve(
            user_id=user_id,
            query="",
        )
