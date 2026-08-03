import asyncio

import pytest

from app.modules.emotion.execution_context import (
    EmotionExecutionContext,
    bind_emotion_execution_context,
    get_emotion_execution_context,
    reset_emotion_execution_context,
    set_candidate_emotion,
)
from app.modules.emotion.state import EmotionState


def test_execution_context_binds_candidate_once_and_resets() -> None:
    token = bind_emotion_execution_context(
        EmotionExecutionContext(user_id="user-a")
    )
    candidate = EmotionState(user_id="user-a", dominant_emotion="happy")
    try:
        set_candidate_emotion(candidate)
        context = get_emotion_execution_context()
        assert context is not None
        assert context.candidate is candidate
        with pytest.raises(RuntimeError, match="already set"):
            set_candidate_emotion(candidate)
    finally:
        reset_emotion_execution_context(token)

    assert get_emotion_execution_context() is None


def test_execution_context_rejects_candidate_for_another_user() -> None:
    token = bind_emotion_execution_context(
        EmotionExecutionContext(user_id="user-a")
    )
    try:
        with pytest.raises(ValueError, match="user_id"):
            set_candidate_emotion(EmotionState(user_id="user-b"))
    finally:
        reset_emotion_execution_context(token)


@pytest.mark.anyio
async def test_execution_context_is_isolated_between_concurrent_requests() -> None:
    async def run(user_id, emotion):
        token = bind_emotion_execution_context(
            EmotionExecutionContext(user_id=user_id)
        )
        try:
            await asyncio.sleep(0)
            set_candidate_emotion(
                EmotionState(user_id=user_id, dominant_emotion=emotion)
            )
            await asyncio.sleep(0)
            return get_emotion_execution_context().candidate
        finally:
            reset_emotion_execution_context(token)

    first, second = await asyncio.gather(
        run("user-a", "happy"),
        run("user-b", "concerned"),
    )

    assert first.user_id == "user-a"
    assert first.dominant_emotion == "happy"
    assert second.user_id == "user-b"
    assert second.dominant_emotion == "concerned"
