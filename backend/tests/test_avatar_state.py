from dataclasses import FrozenInstanceError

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
