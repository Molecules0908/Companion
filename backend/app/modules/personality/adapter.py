from app.core.companion import CompanionProfile
from app.modules.personality.profile import PersonalityProfile


class LegacyPersonalityAdapter:
    """Convert the legacy configuration model to the canonical profile."""

    @staticmethod
    def to_companion_profile(
        profile: PersonalityProfile,
    ) -> CompanionProfile:
        personality = ", ".join(profile.traits)
        return CompanionProfile(
            name=profile.name,
            personality=personality,
            speaking_style=profile.style,
            description=personality,
            tone=profile.style,
            traits=tuple(profile.traits),
            communication_style=profile.style,
        )
