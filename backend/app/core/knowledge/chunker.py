from typing import Protocol, runtime_checkable

from app.core.knowledge.models import (
    KnowledgeChunk,
    KnowledgeDocument,
)


@runtime_checkable
class KnowledgeChunker(Protocol):
    def chunk(
        self,
        document: KnowledgeDocument,
    ) -> list[KnowledgeChunk]:
        ...
