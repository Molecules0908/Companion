from app.core.avatar import AvatarState
from app.modules.avatar.profile import AvatarProfile
from app.modules.avatar.repository import AvatarRepository


class AvatarProvider:
    """Read-only access to persisted Avatar definitions and state."""

    def __init__(self, repository: AvatarRepository) -> None:
        self._repository = repository

    def get_profile(self, avatar_id: str) -> AvatarProfile | None:
        return self._repository.get_profile(avatar_id)

    def get_state(self, avatar_id: str) -> AvatarState | None:
        return self._repository.get_state(avatar_id)

