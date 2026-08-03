from typing import Protocol

from app.memory.extractor import MemoryCandidate
from app.memory.types import MemoryType


class MemoryPolicy(Protocol):
    def should_save(self, candidate: MemoryCandidate, importance: float) -> bool: ...


class DefaultMemoryPolicy:
    _ALLOWED = frozenset(
        {
            MemoryType.IDENTITY,
            MemoryType.PREFERENCE,
            MemoryType.GOAL,
            MemoryType.HABIT,
            MemoryType.RELATIONSHIP,
        }
    )

    def __init__(self, minimum_importance: float = 0.6) -> None:
        self.minimum_importance = minimum_importance

    def should_save(self, candidate: MemoryCandidate, importance: float) -> bool:
        return candidate.type in self._ALLOWED and importance >= self.minimum_importance
