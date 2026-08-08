from app.core.contracts.memory import MemoryProvider
from app.memory.models import Memory
from app.memory.retrieval import MemoryRetriever
from app.memory.service import MemoryService


class AgentMemoryProvider(MemoryProvider):
    """Read-only adapter from MemoryService to Agent memory context."""

    def __init__(
        self,
        service: MemoryService,
        *,
        limit: int = 10,
        retriever: MemoryRetriever | None = None,
    ) -> None:
        self.service = service
        self.limit = limit
        self.retriever = retriever or MemoryRetriever()

    async def retrieve(
        self,
        user_id: str,
        query: str,
        limit: int = 5,
    ) -> list[str]:
        memories = self.service.list_memories(user_id)
        ranked = self.retriever.retrieve(
            query,
            memories,
            limit=limit,
        )
        return [self._format(memory) for memory in ranked]

    async def retrieve_all(self, user_id: str) -> list[str]:
        memories = self.service.search_memories(
            "",
            user_id=user_id,
            limit=self.limit,
        )
        return [self._format(memory) for memory in memories]

    @staticmethod
    def _format(memory: Memory) -> str:
        key = memory.metadata.get("key")
        if isinstance(key, str) and key:
            return f"{key}: {memory.content}"
        if memory.metadata.get("compatibility_format") == "plain":
            return memory.content
        return f"[{memory.type.value}] {memory.content}"
