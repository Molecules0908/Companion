from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from enum import Enum


class AvatarLifecycleState(str, Enum):
    LISTENING = "listening"
    THINKING = "thinking"
    SPEAKING = "speaking"
    IDLE = "idle"


def _utc_now() -> datetime:
    return datetime.now(UTC)


@dataclass(frozen=True, kw_only=True)
class AvatarLifecycleEvent:
    state: AvatarLifecycleState
    created_at: datetime = field(default_factory=_utc_now)

    def __post_init__(self) -> None:
        if (
            self.created_at.tzinfo is None
            or self.created_at.utcoffset() != timedelta(0)
        ):
            raise ValueError(
                "created_at must be a UTC-aware datetime"
            )
