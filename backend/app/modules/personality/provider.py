from app.core.companion import CompanionProfile
from app.modules.personality.adapter import LegacyPersonalityAdapter


class PersonalityProvider:
    """
    Adapter between personality system
    and conversation runtime.
    """

    def __init__(
        self,
        service: object,
    ):
        self.service = service

    def get_personality(self, user_id: str) -> CompanionProfile | None:
        del user_id
        if hasattr(self.service, "get_default_profile"):
            profile = self.service.get_default_profile()
            if profile is None and hasattr(self.service, "create_companion"):
                profile = self.service.create_companion(
                    "Companion",
                    "warm, patient, supportive",
                    "friendly",
                )
        else:
            legacy = self.service.get_profile()
            profile = LegacyPersonalityAdapter().to_companion_profile(legacy)
        return profile

    def get_profile(self) -> CompanionProfile | None:
        """Compatibility alias for callers without a user identifier."""

        return self.get_personality("default")
