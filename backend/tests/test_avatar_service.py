from datetime import UTC, datetime

from app.core.avatar import AvatarState
from app.modules.avatar.provider import AvatarProvider
from app.modules.avatar.service import AvatarService


class Repository:
    def __init__(self, state=None):
        self.state = state

    def get_profile(self, avatar_id):
        return None

    def get_state(self, avatar_id):
        return self.state if self.state and self.state.avatar_id == avatar_id else None

    def mutate_state(self, avatar_id, transition):
        self.state = transition(self.get_state(avatar_id))
        return self.state


def test_provider_reads_state_without_write_api() -> None:
    state = AvatarState.default()
    provider = AvatarProvider(Repository(state))

    assert provider.get_state("default") is state
    assert not hasattr(provider, "update_state")


def test_service_creates_default_for_avatar_id() -> None:
    now = datetime(2026, 8, 3, tzinfo=UTC)
    repository = Repository()
    state = AvatarService(repository, clock=lambda: now).get_or_create(
        "avatar-a"
    )

    assert state.avatar_id == "avatar-a"
    assert state.updated_at == now


def test_stale_candidate_does_not_overwrite_new_state() -> None:
    base_time = datetime(2026, 8, 3, tzinfo=UTC)
    base = AvatarState(
        status="idle", expression="idle", action="none",
        avatar_id="avatar-a", updated_at=base_time,
    )
    newer = AvatarState(
        status="idle", expression="happy", action="none",
        avatar_id="avatar-a", updated_at=base_time.replace(microsecond=1),
    )
    repository = Repository(newer)
    candidate = AvatarState(
        status="idle", expression="concerned", action="none",
        avatar_id="avatar-a", updated_at=base_time.replace(microsecond=2),
    )

    committed = AvatarService(repository).commit_candidate(
        candidate,
        expected_avatar_id="avatar-a",
        expected_updated_at=base.updated_at,
    )

    assert committed is newer
    assert repository.state is newer


def test_absent_baseline_does_not_overwrite_concurrently_created_state():
    now = datetime(2026, 8, 3, tzinfo=UTC)
    concurrently_created = AvatarState(
        status="idle",
        expression="happy",
        action="wave",
        avatar_id="avatar-a",
        updated_at=now,
    )
    repository = Repository(concurrently_created)
    older_candidate = AvatarState(
        status="idle",
        expression="concerned",
        action="nod",
        avatar_id="avatar-a",
        updated_at=now.replace(microsecond=1),
    )

    result = AvatarService(repository).commit_candidate(
        older_candidate,
        expected_avatar_id="avatar-a",
        expected_updated_at=None,
        expected_exists=False,
    )

    assert result is concurrently_created
    assert repository.state is concurrently_created
