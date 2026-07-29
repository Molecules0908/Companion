from app.core.knowledge import KnowledgeChunk


class KeywordRetriever:
    """Retrieve chunks with deterministic substring scoring."""

    def __init__(
        self,
        chunks: list[KnowledgeChunk],
    ) -> None:
        self.chunks = list(chunks)

    def retrieve(
        self,
        query: str,
        limit: int = 5,
    ) -> list[KnowledgeChunk]:
        normalized = query.strip().casefold()
        if normalized == "" or limit <= 0:
            return []

        keywords = list(
            dict.fromkeys(normalized.split())
        )
        scored: list[tuple[int, int, KnowledgeChunk]] = []
        for index, knowledge_chunk in enumerate(self.chunks):
            content = knowledge_chunk.content.casefold()
            score = sum(
                content.count(keyword)
                for keyword in keywords
            )
            if score > 0:
                scored.append(
                    (score, index, knowledge_chunk)
                )

        scored.sort(
            key=lambda item: (-item[0], item[1])
        )
        return [
            knowledge_chunk
            for _, _, knowledge_chunk in scored[:limit]
        ]
