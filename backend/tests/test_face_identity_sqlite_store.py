from datetime import UTC, datetime, timedelta

from app.core.vision import FaceIdentity
from app.modules.vision.sqlite_store import (
    SQLiteFaceIdentityStore,
)


def make_identity(
    identity_id: str,
    user_id: str,
    created_at: datetime,
) -> FaceIdentity:
    return FaceIdentity(
        identity_id=identity_id,
        user_id=user_id,
        embedding=(0.1, 0.2),
        created_at=created_at,
    )


def test_store_recovers_identity_across_instances(tmp_path):
    path = tmp_path / "vision.db"
    identity = make_identity(
        "identity-1",
        "user-a",
        datetime.now(UTC),
    )
    SQLiteFaceIdentityStore(path).save(identity)

    restored = SQLiteFaceIdentityStore(path).get(
        identity.identity_id
    )

    assert restored == identity
    assert restored is not None
    assert restored.embedding == (0.1, 0.2)
    assert isinstance(restored.embedding, tuple)
    assert restored.created_at.tzinfo is UTC
    assert SQLiteFaceIdentityStore(path).get("missing") is None


def test_store_lists_stably_and_isolates_users(tmp_path):
    store = SQLiteFaceIdentityStore(tmp_path / "vision.db")
    now = datetime.now(UTC)
    later = make_identity(
        "identity-z",
        "user-a",
        now,
    )
    same_b = make_identity(
        "identity-b",
        "user-a",
        now - timedelta(minutes=1),
    )
    same_a = make_identity(
        "identity-a",
        "user-a",
        now - timedelta(minutes=1),
    )
    other = make_identity(
        "identity-other",
        "user-b",
        now - timedelta(minutes=2),
    )
    for identity in (later, same_b, other, same_a):
        store.save(identity)

    assert store.list_identities() == [
        other,
        same_a,
        same_b,
        later,
    ]
    assert store.list_by_user("user-a") == [
        same_a,
        same_b,
        later,
    ]
    assert store.list_by_user("user-b") == [other]
    assert store.list_by_user("missing") == []
