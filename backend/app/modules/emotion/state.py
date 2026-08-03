from dataclasses import dataclass, field
from datetime import UTC, datetime
from math import isfinite


SUPPORTED_EMOTIONS = frozenset(
    {
        "neutral",
        "happy",
        "calm",
        "curious",
        "concerned",
        "excited",
        "sad",
    }
)


def _utc_now() -> datetime:
    return datetime.now(UTC)


def _validate_number(
    name: str,
    value: float,
    minimum: float,
    maximum: float,
) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{name} must be a number")
    result = float(value)
    if not isfinite(result) or not minimum <= result <= maximum:
        raise ValueError(f"{name} must be between {minimum} and {maximum}")
    return result


@dataclass(frozen=True, kw_only=True, slots=True)
class EmotionState:
    """Persistent Companion emotion state for one user."""

    user_id: str
    dominant_emotion: str = "neutral"
    valence: float = 0.0
    arousal: float = 0.0
    intensity: float = 0.0
    created_at: datetime = field(default_factory=_utc_now)
    updated_at: datetime = field(default_factory=_utc_now)

    def __post_init__(self) -> None:
        if not isinstance(self.user_id, str) or not self.user_id.strip():
            raise ValueError("user_id must be non-empty text")
        if self.dominant_emotion not in SUPPORTED_EMOTIONS:
            raise ValueError("dominant_emotion is not supported")
        object.__setattr__(self, "user_id", self.user_id.strip())
        object.__setattr__(
            self,
            "valence",
            _validate_number("valence", self.valence, -1.0, 1.0),
        )
        for name in ("arousal", "intensity"):
            object.__setattr__(
                self,
                name,
                _validate_number(name, getattr(self, name), 0.0, 1.0),
            )
        for name in ("created_at", "updated_at"):
            value = getattr(self, name)
            if not isinstance(value, datetime):
                raise TypeError(f"{name} must be a datetime")
            if value.tzinfo is None:
                raise ValueError(f"{name} must be timezone-aware")
            object.__setattr__(self, name, value.astimezone(UTC))
