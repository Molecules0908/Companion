from typing import Protocol, runtime_checkable

from app.core.knowledge.models import KnowledgeChunk


@runtime_checkable
class KnowledgeRetriever(Protocol):
    def retrieve(
        self,
        query: str,
        limit: int = 5,
    ) -> list[KnowledgeChunk]:
        ...
