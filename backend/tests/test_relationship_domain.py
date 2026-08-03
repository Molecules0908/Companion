from dataclasses import FrozenInstanceError
from datetime import UTC, datetime, timedelta, timezone

import pytest

from app.modules.relationship.models import RelationshipState


def test_relationship_state_has_immutable_utc_defaults() -> None:
    state = RelationshipState(user_id="user-a")

    assert state.familiarity == 0.0
    assert state.trust == 0.0
    assert state.affection == 0.0
    assert state.interaction_count == 0
    assert state.last_interaction_time is None
    assert state.created_at.tzinfo is UTC
    assert state.updated_at.tzinfo is UTC
    with pytest.raises(FrozenInstanceError):
        state.trust = 0.5


@pytest.mark.parametrize("field", ["familiarity", "trust", "affection"])
@pytest.mark.parametrize("value", [-0.01, 1.01, float("nan"), float("inf")])
def test_relationship_state_rejects_invalid_strengths(field, value) -> None:
    with pytest.raises(ValueError, match="between 0 and 1"):
        RelationshipState(user_id="user-a", **{field: value})


@pytest.mark.parametrize("value", [True, "0.5", None])
def test_relationship_state_rejects_non_numeric_strengths(value) -> None:
    with pytest.raises(TypeError, match="must be a number"):
        RelationshipState(user_id="user-a", familiarity=value)


@pytest.mark.parametrize("value", [-1, 1.5, True])
def test_relationship_state_rejects_invalid_interaction_count(value) -> None:
    error = TypeError if value is True or isinstance(value, float) else ValueError
    with pytest.raises(error):
        RelationshipState(user_id="user-a", interaction_count=value)


def test_relationship_state_requires_non_empty_user_id() -> None:
    with pytest.raises(ValueError, match="user_id"):
        RelationshipState(user_id="  ")


def test_relationship_state_normalizes_timestamps_to_utc() -> None:
    local_time = datetime(
        2026,
        8,
        3,
        12,
        tzinfo=timezone(timedelta(hours=8)),
    )

    state = RelationshipState(
        user_id="user-a",
        last_interaction_time=local_time,
        created_at=local_time,
        updated_at=local_time,
    )

    assert state.last_interaction_time.tzinfo is UTC
    assert state.created_at.tzinfo is UTC
    assert state.updated_at.tzinfo is UTC


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("last_interaction_time", "yesterday"),
        ("created_at", None),
        ("updated_at", "today"),
    ],
)
def test_relationship_state_rejects_invalid_timestamp_types(field, value) -> None:
    with pytest.raises(TypeError, match=field):
        RelationshipState(user_id="user-a", **{field: value})
