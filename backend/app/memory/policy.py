from dataclasses import dataclass
from math import isfinite
from typing import Protocol

from app.memory.extractor import MemoryCandidate
from app.memory.importance import (
    MemoryImportanceEvaluator,
    RuleBasedImportanceEvaluator,
)
from app.memory.types import MemoryType


@dataclass(frozen=True, kw_only=True, slots=True)
class MemoryDecision:
    """Immutable result of evaluating one Memory candidate."""

    should_store: bool
    memory_type: MemoryType
    importance: float

    def __post_init__(self) -> None:
        if not isinstance(self.should_store, bool):
            raise TypeError("should_store must be a bool")
        if not isinstance(self.memory_type, MemoryType):
            raise TypeError("memory_type must be a MemoryType")
        if (
            isinstance(self.importance, bool)
            or not isinstance(self.importance, (int, float))
            or not isfinite(self.importance)
            or not 0.0 <= self.importance <= 1.0
        ):
            raise ValueError("importance must be between 0 and 1")
        object.__setattr__(self, "importance", float(self.importance))


class MemoryPolicy(Protocol):
    def decide(self, candidate: MemoryCandidate) -> MemoryDecision: ...

    def should_save(self, candidate: MemoryCandidate, importance: float) -> bool: ...


class DefaultMemoryPolicy:
    _ALLOWED = frozenset(
        {
            MemoryType.IDENTITY,
            MemoryType.PREFERENCE,
            MemoryType.EXPERIENCE,
            MemoryType.RELATIONSHIP,
        }
    )

    def __init__(
        self,
        minimum_importance: float = 0.6,
        *,
        evaluator: MemoryImportanceEvaluator | None = None,
    ) -> None:
        self.minimum_importance = minimum_importance
        self.evaluator = evaluator or RuleBasedImportanceEvaluator()

    def decide(self, candidate: MemoryCandidate) -> MemoryDecision:
        importance = self.evaluator.evaluate(candidate)
        return MemoryDecision(
            should_store=self.should_save(candidate, importance),
            memory_type=candidate.type,
            importance=importance,
        )

    def should_save(self, candidate: MemoryCandidate, importance: float) -> bool:
        return candidate.type in self._ALLOWED and importance >= self.minimum_importance
