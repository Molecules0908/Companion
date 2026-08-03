from datetime import datetime, timezone

import pytest

from app.core.context.conversation_context import ConversationContext
from app.core.orchestrator.orchestrator import ConversationOrchestrator
from app.modules.emotion.execution_context import (
    EmotionExecutionContext,
    bind_emotion_execution_context,
    get_emotion_execution_context,
    reset_emotion_execution_context,
)
from app.modules.emotion.state import EmotionState


NOW = datetime(2026, 8, 3, tzinfo=timezone.utc)


class Memory:
    async def retrieve(self, user_id, query):
        return []


class Output:
    async def send(self, message):
        return None


class LLM:
    def __init__(self):
        self.prompt = None

    async def generate(self, prompt):
        self.prompt = prompt
        return "reply"


class Provider:
    def __init__(self, state=None, error=None):
        self.state = state
        self.error = error
        self.calls = []

    def get_emotion(self, user_id):
        self.calls.append(user_id)
        if self.error:
            raise self.error
        return self.state


class Policy:
    def __init__(self, candidate=None, error=None):
        self.candidate = candidate
        self.error = error
        self.calls = []

    def evaluate(self, state, message, now):
        self.calls.append((state, message, now))
        if self.error:
            raise self.error
        return self.candidate


@pytest.mark.anyio
async def test_runtime_builds_candidate_context_for_current_user() -> None:
    current = EmotionState(user_id="user-a")
    candidate = EmotionState(
        user_id="user-a",
        dominant_emotion="concerned",
        valence=-0.3,
        arousal=0.4,
        intensity=0.6,
    )
    provider = Provider(current)
    policy = Policy(candidate)
    llm = LLM()
    orchestrator = ConversationOrchestrator(
        memory=Memory(),
        emotion=provider,
        emotion_policy=policy,
        emotion_clock=lambda: NOW,
        llm=llm,
        output=Output(),
    )
    token = bind_emotion_execution_context(
        EmotionExecutionContext(user_id="user-a")
    )
    try:
        result = await orchestrator.handle(
            ConversationContext(user_id="user-a", message="我有点累")
        )
        execution_context = get_emotion_execution_context()
        assert execution_context is not None
        assert execution_context.candidate is candidate
    finally:
        reset_emotion_execution_context(token)

    assert result == "reply"
    assert provider.calls == ["user-a"]
    assert policy.calls == [(current, "我有点累", NOW)]
    assert "Dominant Emotion: concerned" in llm.prompt
    assert "Valence: -0.3" in llm.prompt


@pytest.mark.anyio
@pytest.mark.parametrize("failure", ["provider", "policy", "builder"])
async def test_companion_emotion_failure_is_fail_open(failure) -> None:
    state = EmotionState(user_id="user-a")
    provider = Provider(
        state,
        error=RuntimeError("provider failed") if failure == "provider" else None,
    )
    policy = Policy(
        state,
        error=RuntimeError("policy failed") if failure == "policy" else None,
    )

    class Builder:
        def build(self, candidate):
            if failure == "builder":
                raise RuntimeError("builder failed")
            return candidate

    llm = LLM()
    orchestrator = ConversationOrchestrator(
        memory=Memory(),
        emotion=provider,
        emotion_policy=policy,
        emotion_context_builder=Builder(),
        llm=llm,
        output=Output(),
    )
    token = bind_emotion_execution_context(
        EmotionExecutionContext(user_id="user-a")
    )
    try:
        assert await orchestrator.handle(
            ConversationContext(user_id="user-a", message="hello")
        ) == "reply"
        context = get_emotion_execution_context()
        assert context is not None
        assert context.candidate is None
    finally:
        reset_emotion_execution_context(token)
