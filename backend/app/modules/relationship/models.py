from dataclasses import dataclass, field
from datetime import UTC, datetime
from math import isfinite


def _utc_now() -> datetime:
    return datetime.now(UTC)


def _validate_strength(name: str, value: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{name} must be a number")
    result = float(value)
    if not isfinite(result) or not 0.0 <= result <= 1.0:
        raise ValueError(f"{name} must be between 0 and 1")
    return result


@dataclass(frozen=True, kw_only=True, slots=True)
class RelationshipState:
    """Immutable long-term relationship snapshot for one user."""

    user_id: str
    familiarity: float = 0.0
    trust: float = 0.0
    affection: float = 0.0
    interaction_count: int = 0
    last_interaction_time: datetime | None = None
    created_at: datetime = field(default_factory=_utc_now)
    updated_at: datetime = field(default_factory=_utc_now)

    def __post_init__(self) -> None:
        if not isinstance(self.user_id, str) or not self.user_id.strip():
            raise ValueError("user_id must be non-empty text")
        object.__setattr__(self, "user_id", self.user_id.strip())
        for name in ("familiarity", "trust", "affection"):
            object.__setattr__(
                self,
                name,
                _validate_strength(name, getattr(self, name)),
            )
        if isinstance(self.interaction_count, bool) or not isinstance(
            self.interaction_count,
            int,
        ):
            raise TypeError("interaction_count must be an integer")
        if self.interaction_count < 0:
            raise ValueError("interaction_count must be non-negative")
        for name in ("last_interaction_time", "created_at", "updated_at"):
            value = getattr(self, name)
            if value is None:
                if name != "last_interaction_time":
                    raise TypeError(f"{name} must be a datetime")
                continue
            if not isinstance(value, datetime):
                raise TypeError(f"{name} must be a datetime")
            if value.tzinfo is None:
                raise ValueError(f"{name} must be timezone-aware")
            object.__setattr__(self, name, value.astimezone(UTC))
