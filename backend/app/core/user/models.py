from dataclasses import dataclass, field
from datetime import UTC, datetime
from uuid import uuid4


def _new_id() -> str:
    return str(uuid4())


def _utc_now() -> datetime:
    return datetime.now(UTC)


@dataclass(frozen=True, kw_only=True)
class User:
    """An immutable user identity snapshot."""

    display_name: str
    user_id: str = field(default_factory=_new_id)
    created_at: datetime = field(default_factory=_utc_now)
