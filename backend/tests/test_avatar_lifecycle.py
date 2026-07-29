from dataclasses import FrozenInstanceError
from datetime import UTC, datetime, timedelta, timezone

import pytest

from app.core.avatar import (
    AvatarLifecycleEvent,
    AvatarLifecycleState,
)


def test_lifecycle_state_string_values():
    assert [state.value for state in AvatarLifecycleState] == [
        "listening",
        "thinking",
        "speaking",
        "idle",
    ]


def test_lifecycle_event_defaults_to_utc_and_is_frozen():
    event = AvatarLifecycleEvent(
        state=AvatarLifecycleState.LISTENING,
    )

    assert event.created_at.tzinfo is UTC
    with pytest.raises(FrozenInstanceError):
        event.state = AvatarLifecycleState.IDLE
    with pytest.raises(TypeError):
        AvatarLifecycleEvent(AvatarLifecycleState.IDLE)


@pytest.mark.parametrize(
    "created_at",
    [
        datetime(2026, 1, 1),
        datetime(
            2026,
            1,
            1,
            tzinfo=timezone(timedelta(hours=8)),
        ),
    ],
)
def test_lifecycle_event_rejects_non_utc_datetime(
    created_at,
):
    with pytest.raises(
        ValueError,
        match="created_at must be a UTC-aware datetime",
    ):
        AvatarLifecycleEvent(
            state=AvatarLifecycleState.IDLE,
            created_at=created_at,
        )
