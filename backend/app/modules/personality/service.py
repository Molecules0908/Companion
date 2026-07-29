from app.modules.personality.profile import PersonalityProfile


class PersonalityService:
    """
    Personality business service.
    """

    def __init__(
        self,
        profile: PersonalityProfile,
    ):
        self.profile = profile

    def get_profile(
        self,
    ) -> PersonalityProfile:
        """
        Get current personality profile.
        """

        return self.profile

    def update_profile(
        self,
        profile: PersonalityProfile,
    ) -> None:
        """
        Update personality profile.
        """

        self.profile = profile