from datetime import UTC, datetime

import pytest

from app.core.avatar import AvatarState
from app.modules.avatar.profile import AvatarProfile
from app.modules.avatar.sqlite_repository import SQLiteAvatarRepository


def profile(avatar_id="avatar-a"):
    return AvatarProfile(
        avatar_id=avatar_id,
        name="Companion",
        avatar_type="sprite-2d",
        asset_reference="avatars/companion",
        expression_set=("idle", "happy"),
        animation_set=("idle", "talking"),
        companion_id="companion-a",
    )


def state(avatar_id="avatar-a", expression="idle"):
    return AvatarState(
        status="idle",
        expression=expression,
        action="none",
        avatar_id=avatar_id,
        updated_at=datetime(2026, 8, 3, tzinfo=UTC),
    )


def test_repository_persists_profile_and_state_across_instances(tmp_path):
    path = tmp_path / "avatar.db"
    first = SQLiteAvatarRepository(path)
    first.save_profile(profile())
    first.save_state(state())

    second = SQLiteAvatarRepository(path)

    assert second.get_profile("avatar-a") == profile()
    assert second.get_state("avatar-a") == state()
    assert second.get_state("other") is None


def test_repository_updates_state_without_crossing_avatar_ids(tmp_path):
    repository = SQLiteAvatarRepository(tmp_path / "avatar.db")
    repository.save_state(state("avatar-a"))
    repository.save_state(state("avatar-b"))

    repository.update_state(state("avatar-a", "happy"))

    assert repository.get_state("avatar-a").expression == "happy"
    assert repository.get_state("avatar-b").expression == "idle"


def test_repository_mutate_is_atomic_boundary(tmp_path):
    repository = SQLiteAvatarRepository(tmp_path / "avatar.db")
    repository.save_state(state())

    updated = repository.mutate_state(
        "avatar-a",
        lambda current: AvatarState(
            status=current.status,
            expression="concerned",
            action=current.action,
            avatar_id=current.avatar_id,
            updated_at=current.updated_at,
        ),
    )

    assert updated.expression == "concerned"
    assert repository.get_state("avatar-a") == updated


def test_update_missing_state_raises(tmp_path):
    repository = SQLiteAvatarRepository(tmp_path / "avatar.db")
    with pytest.raises(KeyError, match="missing"):
        repository.update_state(state("missing"))

