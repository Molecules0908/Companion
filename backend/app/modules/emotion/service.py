from collections.abc import Callable
from dataclasses import replace
from datetime import UTC, datetime

from app.modules.emotion.repository import EmotionRepository
from app.modules.emotion.state import EmotionState


class EmotionService:
    """Persistent Companion emotion state operations."""

    def __init__(
        self,
        repository: EmotionRepository,
        *,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self.repository = repository
        self.clock = clock or (lambda: datetime.now(UTC))

    def get_emotion(self, user_id: str) -> EmotionState | None:
        return self.repository.get(user_id)

    def get_or_create(self, user_id: str) -> EmotionState:
        now = self.clock().astimezone(UTC)
        return self.repository.mutate(
            user_id,
            lambda state: state or EmotionState(
                user_id=user_id,
                created_at=now,
                updated_at=now,
            ),
        )

    def commit_candidate(
        self,
        candidate: EmotionState,
        *,
        expected_user_id: str | None = None,
        expected_updated_at: datetime | None = None,
    ) -> EmotionState:
        user_id = expected_user_id or candidate.user_id
        if candidate.user_id != user_id:
            raise ValueError("candidate user_id does not match request user_id")

        def transition(current: EmotionState | None) -> EmotionState:
            if (
                current is not None
                and expected_updated_at is not None
                and current.updated_at != expected_updated_at
            ):
                return current
            if current is None:
                return candidate
            return replace(candidate, created_at=current.created_at)

        return self.repository.mutate(user_id, transition)
