from dataclasses import dataclass, field
from datetime import UTC, datetime
from uuid import uuid4


def _new_id() -> str:
    return str(uuid4())


def _utc_now() -> datetime:
    return datetime.now(UTC)


@dataclass(frozen=True, kw_only=True)
class CompanionProfile:
    """An immutable Companion identity snapshot."""

    name: str
    personality: str
    speaking_style: str
    description: str = "温暖可靠的AI伙伴"
    tone: str = "warm"
    traits: tuple[str, ...] = (
        "friendly",
        "patient",
        "supportive",
    )
    communication_style: str = "自然、简洁、有陪伴感"
    companion_id: str = field(default_factory=_new_id)
    created_at: datetime = field(default_factory=_utc_now)
    updated_at: datetime = field(default_factory=_utc_now)

    def __post_init__(self) -> None:
        object.__setattr__(self, "traits", tuple(self.traits))


@dataclass(frozen=True, kw_only=True)
class PersonalityAvatarHint:
    """Personality-derived display hint without Avatar behavior."""

    emotion_bias: str
