from dataclasses import FrozenInstanceError
from datetime import UTC, datetime

import pytest

from app.core.avatar import AvatarController, AvatarState


@pytest.mark.parametrize(
    "status",
    ["idle", "listening", "thinking", "speaking", "sleeping"],
)
def test_avatar_state_accepts_supported_status(status):
    assert AvatarState(
        status=status,
        expression="neutral",
        action="none",
    ).status == status


@pytest.mark.parametrize(
    "expression",
    ["neutral", "happy", "sad", "concerned", "excited"],
)
def test_avatar_state_accepts_supported_expression(expression):
    assert AvatarState(
        status="idle",
        expression=expression,
        action="none",
    ).expression == expression


@pytest.mark.parametrize(
    "action",
    ["none", "wave", "blink", "nod", "shake"],
)
def test_avatar_state_accepts_supported_action(action):
    assert AvatarState(
        status="idle",
        expression="neutral",
        action=action,
    ).action == action


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("status", "running"),
        ("expression", "angry"),
        ("action", "dance"),
    ],
)
def test_avatar_state_rejects_invalid_values(field, value):
    values = {
        "status": "idle",
        "expression": "neutral",
        "action": "none",
    }
    values[field] = value

    with pytest.raises(ValueError):
        AvatarState(**values)


def test_avatar_state_is_frozen_and_keyword_only():
    state = AvatarState.default()

    with pytest.raises(FrozenInstanceError):
        state.status = "sleeping"
    with pytest.raises(TypeError):
        AvatarState("idle", "neutral", "none")


def test_avatar_state_default_returns_fresh_default_snapshots():
    first = AvatarState.default()
    second = AvatarState.default()

    assert first == AvatarState(
        status="idle",
        expression="neutral",
        action="none",
    )
    assert second == first
    assert second is not first


def test_avatar_controller_protocol_accepts_conforming_object():
    class FakeController:
        def decide(self, context):
            return AvatarState.default()

    assert isinstance(FakeController(), AvatarController)


def test_avatar_state_exposes_compatible_runtime_fields() -> None:
    now = datetime(2026, 8, 3, tzinfo=UTC)
    state = AvatarState(
        status="thinking",
        expression="happy",
        action="wave",
        avatar_id="avatar-a",
        visibility="visible",
        updated_at=now,
    )

    assert state.avatar_id == "avatar-a"
    assert state.visibility == "visible"
    assert state.updated_at == now
    assert state.current_expression == "happy"
    assert state.current_animation == "wave"


def test_avatar_state_rejects_invalid_visibility_and_naive_time() -> None:
    with pytest.raises(ValueError, match="visibility"):
        AvatarState(
            status="idle",
            expression="neutral",
            action="none",
            visibility="unknown",
        )
    with pytest.raises(ValueError, match="updated_at"):
        AvatarState(
            status="idle",
            expression="neutral",
            action="none",
            updated_at=datetime(2026, 8, 3),
        )
