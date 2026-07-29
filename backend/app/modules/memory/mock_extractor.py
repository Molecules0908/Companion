from app.core.memory import MemoryCandidate


class MockMemoryExtractor:
    """Deterministic MemoryExtractor for tests."""

    def __init__(
        self,
        candidates: list[MemoryCandidate] | None = None,
        *,
        error: Exception | None = None,
    ) -> None:
        self._candidates = list(candidates or [])
        self._error = error
        self.calls: list[tuple[str, str]] = []

    def extract(
        self,
        message: str,
        user_id: str,
    ) -> list[MemoryCandidate]:
        self.calls.append((message, user_id))
        if self._error is not None:
            raise self._error
        return list(self._candidates)
