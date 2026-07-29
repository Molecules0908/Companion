import json

from app.modules.personality.profile import PersonalityProfile


class PersonalityLoader:
    """
    Load personality profile from configuration.
    """

    def __init__(
        self,
        path: str,
    ):
        self.path = path

    def load(
        self,
    ) -> PersonalityProfile:
        """
        Load personality configuration.
        """

        with open(
            self.path,
            "r",
            encoding="utf-8",
        ) as file:
            data = json.load(file)

        return PersonalityProfile(
            name=data["name"],
            style=data["style"],
            traits=data["traits"],
        )