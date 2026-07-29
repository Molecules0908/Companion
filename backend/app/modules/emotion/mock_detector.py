from app.core.emotion import EmotionState


class MockEmotionDetector:
    """Configurable detector for consumer tests."""

    def __init__(
        self,
        state: EmotionState,
        *,
        error: Exception | None = None,
    ) -> None:
        self.state = state
        self.error = error
        self.messages: list[str] = []

    def detect(self, message: str) -> EmotionState:
        self.messages.append(message)
        if self.error is not None:
            raise self.error
        return self.state
