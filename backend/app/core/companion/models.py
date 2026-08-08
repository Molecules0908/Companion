from dataclasses import dataclass, field
from datetime import UTC, datetime
from uuid import uuid4

from app.core.companion.personality import PersonalityTraits, SpeakingStyle
from app.core.companion.references import AvatarReference, VoiceReference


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
    identity: str = "温暖可靠的 AI 伙伴"
    traits: PersonalityTraits = field(default_factory=PersonalityTraits)
    style: SpeakingStyle | None = None
    behavior_rules: tuple[str, ...] = ()
    preferences: tuple[str, ...] = ()
    voice_reference: VoiceReference | None = None
    avatar_reference: AvatarReference | None = None
    companion_id: str = field(default_factory=_new_id)
    created_at: datetime = field(default_factory=_utc_now)
    updated_at: datetime = field(default_factory=_utc_now)

    def __post_init__(self) -> None:
        if not isinstance(self.identity, str) or not self.identity.strip():
            raise ValueError("identity must be non-empty text")
        if not isinstance(self.traits, PersonalityTraits):
            raise TypeError("traits must be PersonalityTraits")
        if self.style is None:
            object.__setattr__(self, "style", SpeakingStyle(tone=self.speaking_style))
        if not isinstance(self.style, SpeakingStyle):
            raise TypeError("style must be SpeakingStyle")
        if self.voice_reference is not None and not isinstance(
            self.voice_reference,
            VoiceReference,
        ):
            raise TypeError("voice_reference must be VoiceReference or None")
        if self.avatar_reference is not None and not isinstance(
            self.avatar_reference,
            AvatarReference,
        ):
            raise TypeError("avatar_reference must be AvatarReference or None")
        object.__setattr__(self, "identity", self.identity.strip())
        object.__setattr__(
            self,
            "behavior_rules",
            self._freeze_text_values("behavior_rules", self.behavior_rules),
        )
        object.__setattr__(
            self,
            "preferences",
            self._freeze_text_values("preferences", self.preferences),
        )

    @staticmethod
    def _freeze_text_values(name: str, values: object) -> tuple[str, ...]:
        if not isinstance(values, (list, tuple)):
            raise TypeError(f"{name} must be a list or tuple")
        result = tuple(values)
        if not all(isinstance(value, str) and value.strip() for value in result):
            raise ValueError(f"{name} must contain non-empty text")
        return tuple(value.strip() for value in result)
