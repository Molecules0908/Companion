from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum
from uuid import uuid4


def _new_id() -> str:
    return str(uuid4())


def _utc_now() -> datetime:
    return datetime.now(UTC)


class MemoryType(StrEnum):
    """The lifetime and relationship scope of a memory."""

    SHORT_TERM = "SHORT_TERM"
    LONG_TERM = "LONG_TERM"
    RELATIONSHIP = "RELATIONSHIP"


@dataclass(frozen=True, kw_only=True)
class MemoryItem:
    """An immutable snapshot of one user memory."""

    user_id: str
    key: str
    value: str
    category: str
    memory_type: MemoryType = MemoryType.LONG_TERM
    importance: float = 0.5
    memory_id: str = field(default_factory=_new_id)
    created_at: datetime = field(default_factory=_utc_now)
    updated_at: datetime = field(default_factory=_utc_now)

    def __post_init__(self) -> None:
        if not 0.0 <= self.importance <= 1.0:
            raise ValueError(
                "Memory importance must be between 0.0 and 1.0"
            )

    @property
    def id(self) -> str:
        """Compatibility view using the v0.48 vocabulary."""

        return self.memory_id

    @property
    def type(self) -> MemoryType:
        """Compatibility view using the v0.48 vocabulary."""

        return self.memory_type

    @property
    def content(self) -> str:
        """Compatibility view using the v0.48 vocabulary."""

        return self.value
