from app.core.knowledge import (
    KnowledgeChunk,
    KnowledgeDocument,
)


class SimpleChunker:
    """Split document text at fixed Python character positions."""

    def __init__(
        self,
        chunk_size: int,
        overlap: int = 0,
    ) -> None:
        if chunk_size <= 0:
            raise ValueError(
                "chunk_size must be greater than zero"
            )
        if overlap < 0 or overlap >= chunk_size:
            raise ValueError(
                "overlap must be between zero and chunk_size"
            )
        self.chunk_size = chunk_size
        self.overlap = overlap

    def chunk(
        self,
        document: KnowledgeDocument,
    ) -> list[KnowledgeChunk]:
        if document.content == "":
            return []

        chunks: list[KnowledgeChunk] = []
        step = self.chunk_size - self.overlap
        start = 0
        while start < len(document.content):
            end = start + self.chunk_size
            chunks.append(
                KnowledgeChunk(
                    content=document.content[start:end],
                    source=document.title,
                )
            )
            if end >= len(document.content):
                break
            start += step
        return chunks
