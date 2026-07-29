from typing import Protocol, runtime_checkable

from app.core.emotion.models import EmotionState


@runtime_checkable
class EmotionDetector(Protocol):
    """Detect a request-scoped user emotion from one message."""

    def detect(self, message: str) -> EmotionState:
        ...
