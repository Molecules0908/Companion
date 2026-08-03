from app.modules.emotion.repository import EmotionRepository
from app.modules.emotion.state import EmotionState


class EmotionProvider:
    """Read-only Runtime access to per-user Companion emotion."""

    def __init__(self, repository: EmotionRepository) -> None:
        self._repository = repository

    def get_emotion(self, user_id: str) -> EmotionState | None:
        return self._repository.get(user_id)
