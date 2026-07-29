from typing import Protocol, runtime_checkable

from app.core.memory.candidate import MemoryCandidate


@runtime_checkable
class MemoryExtractor(Protocol):
    """Extract explicit long-term Memory candidates."""

    def extract(
        self,
        message: str,
        user_id: str,
    ) -> list[MemoryCandidate]: ...
