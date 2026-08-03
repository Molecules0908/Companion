from app.core.companion import CompanionProfile
from app.modules.personality.service import PersonalityService


class PersonalityProvider:
    """
    Adapter between personality system
    and conversation runtime.
    """

    def __init__(
        self,
        service: PersonalityService,
    ):
        self.service = service

    def get_profile(
        self,
    ) -> CompanionProfile:
        """
        Retrieve current personality.
        """

        return self.service.get_profile()

    def build_context(
        self,
        profile: CompanionProfile | None = None,
    ) -> str:
        return self.service.build_personality_context(profile)
