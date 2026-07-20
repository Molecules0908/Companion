from app.modules.personality.profile import PersonalityProfile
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
    ) -> PersonalityProfile:
        """
        Retrieve current personality.
        """

        return self.service.get_profile()