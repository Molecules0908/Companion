from dataclasses import FrozenInstanceError
from datetime import UTC
from uuid import UUID

import pytest

from app.core.vision import FaceIdentity, IdentityMatch


def test_face_identity_defaults_and_immutable_embedding():
    identity = FaceIdentity(
        user_id="user-a",
        embedding=(0.1, 0.2),
    )

    assert UUID(identity.identity_id).version == 4
    assert identity.created_at.tzinfo is UTC
    assert identity.embedding == (0.1, 0.2)
    with pytest.raises(FrozenInstanceError):
        identity.user_id = "changed"


def test_identity_match_defaults_and_optional_miss():
    match = IdentityMatch(
        identity_id=None,
        user_id=None,
        confidence=0.4,
    )

    assert UUID(match.match_id).version == 4
    assert match.created_at.tzinfo is UTC
    assert match.identity_id is None
    assert match.user_id is None


@pytest.mark.parametrize("confidence", [-0.1, 1.1])
def test_identity_match_rejects_invalid_confidence(confidence):
    with pytest.raises(
        ValueError,
        match="^Vision confidence must be between "
        "0.0 and 1.0$",
    ):
        IdentityMatch(
            identity_id=None,
            user_id=None,
            confidence=confidence,
        )
