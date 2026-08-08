from dataclasses import dataclass

from app.core.companion import (
    AvatarReference,
    CompanionProfile,
    PersonalityTraits,
    SpeakingStyle,
    VoiceReference,
)


@dataclass(frozen=True, kw_only=True, slots=True)
class PersonalityContext:
    name: str
    identity: str
    description: str
    traits: PersonalityTraits
    speaking_style: SpeakingStyle
    behavior_rules: tuple[str, ...] = ()
    preferences: tuple[str, ...] = ()
    voice_reference: VoiceReference | None = None
    avatar_reference: AvatarReference | None = None


class PersonalityContextBuilder:
    """Build structured Agent context without producing prompt text."""

    def build(self, profile: CompanionProfile) -> PersonalityContext:
        assert isinstance(profile.style, SpeakingStyle)
        return PersonalityContext(
            name=profile.name,
            identity=profile.identity,
            description=profile.personality,
            traits=profile.traits,
            speaking_style=profile.style,
            behavior_rules=profile.behavior_rules,
            preferences=profile.preferences,
            voice_reference=profile.voice_reference,
            avatar_reference=profile.avatar_reference,
        )
