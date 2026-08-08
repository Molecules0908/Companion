from typing import Protocol

from app.memory.extractor import MemoryCandidate
from app.memory.types import MemoryType


class MemoryImportanceEvaluator(Protocol):
    def evaluate(self, candidate: MemoryCandidate) -> float: ...


class RuleBasedImportanceEvaluator:
    _SCORES = {
        MemoryType.IDENTITY: 0.95,
        MemoryType.RELATIONSHIP: 0.85,
        MemoryType.GOAL: 0.8,
        MemoryType.PREFERENCE: 0.75,
        MemoryType.HABIT: 0.7,
        MemoryType.EXPERIENCE: 0.65,
    }

    def evaluate(self, candidate: MemoryCandidate) -> float:
        return self._SCORES.get(candidate.type, 0.4)
