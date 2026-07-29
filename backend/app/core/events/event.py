from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from uuid import uuid4


@dataclass(frozen=True, kw_only=True)
class Event:
    """Base model for an event that has already occurred."""

    event_id: str = field(
        default_factory=lambda: str(uuid4())
    )
    occurred_at: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    def __post_init__(
        self,
    ) -> None:
        if self.occurred_at.utcoffset() != timedelta(0):
            raise ValueError(
                "occurred_at must be UTC-aware"
            )
