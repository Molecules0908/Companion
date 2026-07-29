from dataclasses import FrozenInstanceError
from datetime import UTC
from uuid import UUID

import pytest

from app.core.avatar import (
    AvatarLifecycleEvent,
    AvatarLifecycleState,
    AvatarState,
)
from app.core.conversation import ChatResult, ConversationMessage


@pytest.mark.parametrize("role", ["user", "assistant"])
def test_conversation_message_defaults_and_valid_roles(role):
    message = ConversationMessage(
        user_id="user-1",
        role=role,
        content="hello",
    )

    assert UUID(message.message_id).version == 4
    assert UUID(message.conversation_id).version == 4
    assert message.created_at.tzinfo is UTC
    assert message.role == role


def test_conversation_message_is_frozen_and_keyword_only():
    message = ConversationMessage(
        user_id="user-1",
        role="user",
        content="hello",
    )

    with pytest.raises(FrozenInstanceError):
        message.content = "changed"
    with pytest.raises(TypeError):
        ConversationMessage("user-1", "user", "hello")


def test_conversation_message_accepts_explicit_conversation_id():
    message = ConversationMessage(
        conversation_id="conversation-1",
        user_id="user-1",
        role="user",
        content="hello",
    )

    assert message.conversation_id == "conversation-1"


def test_chat_result_is_frozen_and_keyword_only():
    result = ChatResult(
        reply="hello",
        conversation_id="conversation-1",
    )

    assert result.reply == "hello"
    assert result.conversation_id == "conversation-1"
    assert result.avatar_state == AvatarState.default()
    assert result.lifecycle_events == ()
    with pytest.raises(FrozenInstanceError):
        result.reply = "changed"
    with pytest.raises(TypeError):
        ChatResult("hello", "conversation-1")


def test_chat_result_accepts_explicit_avatar_state():
    avatar_state = AvatarState(
        status="idle",
        expression="happy",
        action="wave",
    )

    result = ChatResult(
        reply="hello",
        conversation_id="conversation-1",
        avatar_state=avatar_state,
    )

    assert result.avatar_state is avatar_state


def test_chat_result_accepts_lifecycle_event_tuple():
    events = (
        AvatarLifecycleEvent(
            state=AvatarLifecycleState.LISTENING,
        ),
        AvatarLifecycleEvent(
            state=AvatarLifecycleState.IDLE,
        ),
    )

    result = ChatResult(
        reply="hello",
        conversation_id="conversation-1",
        lifecycle_events=events,
    )

    assert result.lifecycle_events is events


@pytest.mark.parametrize(
    "role",
    ["system", "tool", "unknown", ""],
)
def test_conversation_message_rejects_unsupported_role(role):
    with pytest.raises(
        ValueError,
        match=f"^Unsupported conversation role: {role}$",
    ):
        ConversationMessage(
            user_id="user-1",
            role=role,
            content="hello",
        )
