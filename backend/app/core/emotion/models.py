from dataclasses import dataclass


SUPPORTED_EMOTIONS = frozenset(
    {
        "happy",
        "sad",
        "tired",
        "angry",
        "anxious",
        "neutral",
    }
)


@dataclass(frozen=True, kw_only=True)
class EmotionState:
    """Request-scoped observation of the current user's emotion."""

    emotion: str
    intensity: float

    def __post_init__(self) -> None:
        if self.emotion not in SUPPORTED_EMOTIONS:
            raise ValueError(
                f"Unsupported emotion: {self.emotion}"
            )
        if not 0.0 <= self.intensity <= 1.0:
            raise ValueError(
                "Emotion intensity must be between 0.0 and 1.0"
            )
