from dataclasses import dataclass, field
from datetime import UTC, datetime
from uuid import uuid4


CONFIDENCE_ERROR = (
    "Vision confidence must be between 0.0 and 1.0"
)


def validate_confidence(confidence: float) -> None:
    if not 0.0 <= confidence <= 1.0:
        raise ValueError(CONFIDENCE_ERROR)


def _new_id() -> str:
    return str(uuid4())


def _utc_now() -> datetime:
    return datetime.now(UTC)


@dataclass(frozen=True, kw_only=True)
class FaceIdentity:
    """An immutable registered face identity snapshot."""

    user_id: str
    embedding: tuple[float, ...]
    identity_id: str = field(default_factory=_new_id)
    created_at: datetime = field(default_factory=_utc_now)


@dataclass(frozen=True, kw_only=True)
class IdentityMatch:
    """An immutable result of one identity comparison."""

    identity_id: str | None
    user_id: str | None
    confidence: float
    match_id: str = field(default_factory=_new_id)
    created_at: datetime = field(default_factory=_utc_now)

    def __post_init__(self) -> None:
        validate_confidence(self.confidence)
