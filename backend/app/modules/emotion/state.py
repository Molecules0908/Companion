from dataclasses import dataclass


@dataclass
class EmotionState:
    """
    Current emotional state of Companion.

    This represents temporary emotion,
    not permanent personality.
    """

    current: str

    intensity: float