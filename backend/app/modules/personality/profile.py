from dataclasses import dataclass


@dataclass
class PersonalityProfile:
    """
    Basic personality profile.

    Defines how Companion behaves.
    """

    name: str

    style: str

    traits: list[str]