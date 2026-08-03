from datetime import UTC, datetime

import pytest

from app.core.agent.models import FinalAnswer
from app.core.agent.state import AgentState
from app.core.avatar import AvatarState
from app.core.avatar.execution_context import (
    AvatarExecutionContext,
    bind_avatar_execution_context,
    get_avatar_execution_context,
    reset_avatar_execution_context,
)
from app.core.orchestrator.orchestrator import ConversationOrchestrator
from app.modules.avatar.expression_policy import RuleBasedExpressionPolicy
from app.modules.emotion.execution_context import (
    EmotionExecutionContext,
    bind_emotion_execution_context,
    reset_emotion_execution_context,
)
from app.modules.emotion.policy import RuleBasedEmotionPolicy
from app.modules.emotion.state import EmotionState


class Memory:
    async def retrieve_all(self, user_id):
        return []


class Output:
    async def send(self, message):
        return None


class EmotionProvider:
    def get_emotion(self, user_id):
        return EmotionState(user_id=user_id)


class AvatarProvider:
    def get_state(self, avatar_id):
        return AvatarState.default(avatar_id=avatar_id)


class Brain:
    def __init__(self):
        self.context = None

    async def reason(self, context):
        self.context = context
        return FinalAnswer(response="reply")


@pytest.mark.anyio
async def test_runtime_maps_emotion_candidate_into_agent_avatar_context():
    now = datetime(2026, 8, 3, tzinfo=UTC)
    brain = Brain()
    orchestrator = ConversationOrchestrator(
        memory=Memory(),
        emotion=EmotionProvider(),
        emotion_policy=RuleBasedEmotionPolicy(),
        avatar=AvatarProvider(),
        expression_policy=RuleBasedExpressionPolicy(),
        avatar_id="avatar-a",
        avatar_clock=lambda: now,
        agent_brain=brain,
        llm=object(),
        output=Output(),
    )
    emotion_token = bind_emotion_execution_context(
        EmotionExecutionContext(user_id="user-a")
    )
    avatar_token = bind_avatar_execution_context(
        AvatarExecutionContext(
            avatar_state=AvatarState.default(avatar_id="avatar-a"),
            avatar_id="avatar-a",
        )
    )
    try:
        await orchestrator.reason(
            AgentState(
                user_id="user-a",
                user_message="项目成功了，这是好消息",
                conversation_id="conversation-a",
            )
        )
        request_avatar = get_avatar_execution_context()
        assert request_avatar.candidate_state is not None
        assert request_avatar.candidate_state.expression == "happy"
    finally:
        reset_avatar_execution_context(avatar_token)
        reset_emotion_execution_context(emotion_token)

    assert brain.context.avatar_state.expression == "happy"


@pytest.mark.anyio
async def test_avatar_provider_failure_is_fail_open():
    class BrokenAvatarProvider:
        def get_state(self, avatar_id):
            raise RuntimeError("avatar unavailable")

    brain = Brain()
    orchestrator = ConversationOrchestrator(
        memory=Memory(),
        emotion=EmotionProvider(),
        emotion_policy=RuleBasedEmotionPolicy(),
        avatar=BrokenAvatarProvider(),
        expression_policy=RuleBasedExpressionPolicy(),
        agent_brain=brain,
        llm=object(),
        output=Output(),
    )
    emotion_token = bind_emotion_execution_context(
        EmotionExecutionContext(user_id="user-a")
    )
    avatar_token = bind_avatar_execution_context(
        AvatarExecutionContext(avatar_state=AvatarState.default())
    )
    try:
        decision = await orchestrator.reason(
            AgentState(
                user_id="user-a",
                user_message="好消息",
                conversation_id="conversation-a",
            )
        )
    finally:
        reset_avatar_execution_context(avatar_token)
        reset_emotion_execution_context(emotion_token)

    assert decision == FinalAnswer(response="reply")
    assert brain.context.avatar_state is None


@pytest.mark.anyio
async def test_legacy_avatar_controller_failure_is_fail_open():
    class BrokenController:
        def decide(self, context):
            raise RuntimeError("legacy avatar failed")

    brain = Brain()
    orchestrator = ConversationOrchestrator(
        memory=Memory(),
        avatar_controller=BrokenController(),
        agent_brain=brain,
        llm=object(),
        output=Output(),
    )

    decision = await orchestrator.reason(
        AgentState(
            user_id="user-a",
            user_message="hello",
            conversation_id="conversation-a",
        )
    )

    assert decision == FinalAnswer(response="reply")
