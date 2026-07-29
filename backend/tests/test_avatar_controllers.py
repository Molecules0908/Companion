import pytest

from app.core.agent.context import AgentContext
from app.core.avatar import AvatarState
from app.core.emotion import EmotionState
from app.modules.avatar.mock_controller import (
    MockAvatarController,
)
from app.modules.avatar.rule_controller import (
    RuleBasedAvatarController,
)


def make_context(
    emotion_state: EmotionState | None,
) -> AgentContext:
    return AgentContext(
        user_id="user-1",
        conversation_id="conversation-1",
        message="Hello",
        memories=["memory"],
        personality=object(),
        emotion=object(),
        emotion_state=emotion_state,
        tools=[],
        observations=[],
    )


def test_rule_controller_maps_happy_to_wave():
    state = RuleBasedAvatarController().decide(
        make_context(
            EmotionState(
                emotion="happy",
                intensity=1.0,
            )
        )
    )

    assert state == AvatarState(
        status="idle",
        expression="happy",
        action="wave",
    )


@pytest.mark.parametrize("emotion", ["tired", "anxious"])
def test_rule_controller_maps_concern_to_nod(emotion):
    state = RuleBasedAvatarController().decide(
        make_context(
            EmotionState(
                emotion=emotion,
                intensity=1.0,
            )
        )
    )

    assert state == AvatarState(
        status="idle",
        expression="concerned",
        action="nod",
    )


@pytest.mark.parametrize(
    "emotion_state",
    [
        None,
        EmotionState(emotion="neutral", intensity=0.0),
        EmotionState(emotion="sad", intensity=1.0),
        EmotionState(emotion="angry", intensity=1.0),
    ],
)
def test_rule_controller_uses_default_for_other_emotions(
    emotion_state,
):
    assert RuleBasedAvatarController().decide(
        make_context(emotion_state)
    ) == AvatarState.default()


def test_mock_controller_returns_state_and_records_context():
    context = make_context(None)
    state = AvatarState(
        status="idle",
        expression="excited",
        action="blink",
    )
    controller = MockAvatarController(state)

    assert controller.decide(context) is state
    assert controller.contexts == [context]


def test_mock_controller_propagates_configured_error():
    error = RuntimeError("avatar failed")
    controller = MockAvatarController(
        AvatarState.default(),
        error=error,
    )

    with pytest.raises(RuntimeError) as exc_info:
        controller.decide(make_context(None))

    assert exc_info.value is error
