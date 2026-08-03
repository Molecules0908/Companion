from collections.abc import Callable
from datetime import UTC, datetime

from app.core.avatar import AvatarState
from app.modules.avatar.repository import AvatarRepository


class AvatarService:
    def __init__(
        self,
        repository: AvatarRepository,
        *,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self.repository = repository
        self.clock = clock or (lambda: datetime.now(UTC))

    def get_or_create(self, avatar_id: str) -> AvatarState:
        now = self.clock().astimezone(UTC)
        return self.repository.mutate_state(
            avatar_id,
            lambda current: current or AvatarState(
                status="idle",
                expression="idle",
                action="none",
                avatar_id=avatar_id,
                updated_at=now,
            ),
        )

    def commit_candidate(
        self,
        candidate: AvatarState,
        *,
        expected_avatar_id: str,
        expected_updated_at: datetime | None,
        expected_exists: bool | None = None,
    ) -> AvatarState:
        if candidate.avatar_id != expected_avatar_id:
            raise ValueError("candidate avatar_id does not match request avatar_id")

        def transition(current: AvatarState | None) -> AvatarState:
            if expected_exists is False and current is not None:
                return current
            if expected_exists is True and current is None:
                return candidate
            if (
                current is not None
                and expected_updated_at is not None
                and current.updated_at != expected_updated_at
            ):
                return current
            return candidate

        return self.repository.mutate_state(expected_avatar_id, transition)
