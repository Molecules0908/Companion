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