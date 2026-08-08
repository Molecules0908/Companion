from collections.abc import Callable
from datetime import UTC, datetime
import re

from app.memory.models import Memory
from app.memory.types import MemoryType


_TYPE_WEIGHTS = {
    MemoryType.IDENTITY: 1.0,
    MemoryType.PREFERENCE: 0.9,
    MemoryType.RELATIONSHIP: 0.8,
    MemoryType.EXPERIENCE: 0.7,
}


def _tokens(value: str) -> frozenset[str]:
    tokens: list[str] = []
    for token in re.findall(r"[A-Za-z0-9_]+|[\u4e00-\u9fff]+", value):
        normalized = token.casefold()
        if token.isascii() or len(token) <= 2:
            tokens.append(normalized)
        else:
            tokens.extend(
                normalized[index:index + 2]
                for index in range(len(normalized) - 1)
            )
    return frozenset(tokens)


class MemoryRetriever:
    """Rank immutable Memory values using deterministic local signals."""

    def __init__(
        self,
        *,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self.clock = clock or (lambda: datetime.now(UTC))

    def retrieve(
        self,
        query: str,
        memories: list[Memory],
        limit: int = 5,
    ) -> list[Memory]:
        if limit <= 0:
            return []
        now = self.clock().astimezone(UTC)
        query_tokens = _tokens(query)

        def score(memory: Memory) -> float:
            content_tokens = _tokens(memory.content)
            keyword_relevance = (
                len(query_tokens & content_tokens) / len(query_tokens)
                if query_tokens
                else 0.0
            )
            age_days = max(
                0.0,
                (now - memory.updated_at).total_seconds() / 86400,
            )
            recency = 1.0 / (1.0 + age_days / 30.0)
            type_weight = _TYPE_WEIGHTS.get(memory.type, 0.0)
            return (
                keyword_relevance * 0.55
                + memory.importance * 0.25
                + recency * 0.15
                + type_weight * 0.05
            )

        ranked = sorted(
            memories,
            key=lambda memory: (
                -score(memory),
                -memory.updated_at.timestamp(),
                memory.id,
            ),
        )
        return ranked[:limit]
