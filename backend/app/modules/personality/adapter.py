from app.core.companion import CompanionProfile, SpeakingStyle
from app.modules.personality.profile import PersonalityProfile


class LegacyPersonalityAdapter:
    """Convert legacy configuration values into the canonical domain model."""

    def to_companion_profile(
        self,
        profile: PersonalityProfile,
    ) -> CompanionProfile:
        return CompanionProfile(
            name=profile.name,
            personality=", ".join(profile.traits),
            speaking_style=profile.style,
            style=SpeakingStyle(tone=profile.style),
        )

    def to_legacy_profile(
        self,
        profile: CompanionProfile,
    ) -> PersonalityProfile:
        traits = [
            value.strip()
            for value in profile.personality.split(",")
            if value.strip()
        ]
        return PersonalityProfile(
            name=profile.name,
            style=profile.speaking_style,
            traits=traits,
        )
