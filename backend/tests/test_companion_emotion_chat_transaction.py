import pytest

from app.core.companion import CompanionProfile
from app.modules.conversation.chat import ChatService
from app.modules.emotion.execution_context import (
    get_emotion_execution_context,
    set_candidate_emotion,
)
from app.modules.emotion.state import EmotionState
from tests.test_chat_service import (
    RecordingAgentController,
    RecordingCompanionService,
    RecordingConversationService,
)


class CandidateAgent(RecordingAgentController):
    def __init__(self, candidate, **kwargs):
        super().__init__(**kwargs)
        self.candidate = candidate

    async def run(self, **kwargs):
        set_candidate_emotion(self.candidate)
        return await super().run(**kwargs)


class RecordingEmotionService:
    def __init__(self, events, error=None):
        self.events = events
        self.error = error
        self.calls = []

    def commit_candidate(
        self,
        candidate,
        *,
        expected_user_id=None,
        expected_updated_at=None,
    ):
        self.calls.append(
            (candidate, expected_user_id, expected_updated_at)
        )
        self.events.append(("emotion", candidate.dominant_emotion))
        if self.error:
            raise self.error
        return candidate


def build_service(events, *, conversation=None, agent=None, emotion=None):
    profile = CompanionProfile(
        name="Nova",
        personality="patient",
        speaking_style="warm",
    )
    return ChatService(
        conversation or RecordingConversationService(events),
        agent or RecordingAgentController(events=events),
        RecordingCompanionService(profile, events),
        profile.companion_id,
        companion_emotion_service=emotion,
    )


@pytest.mark.anyio
async def test_candidate_commits_only_after_assistant_message_is_saved() -> None:
    events = []
    candidate = EmotionState(
        user_id="user-a",
        dominant_emotion="happy",
    )
    emotion = RecordingEmotionService(events)
    service = build_service(
        events,
        agent=CandidateAgent(candidate, events=events),
        emotion=emotion,
    )

    result = await service.chat("user-a", "好消息")

    assert result.reply == "agent reply"
    assert emotion.calls == [(candidate, "user-a", None)]
    assert events[-2:] == [("save", "assistant"), ("emotion", "happy")]
    assert get_emotion_execution_context() is None


@pytest.mark.anyio
async def test_agent_failure_does_not_commit_candidate() -> None:
    events = []
    candidate = EmotionState(user_id="user-a")
    emotion = RecordingEmotionService(events)
    agent = CandidateAgent(
        candidate,
        events=events,
        error=RuntimeError("agent failed"),
    )
    service = build_service(events, agent=agent, emotion=emotion)

    with pytest.raises(RuntimeError, match="agent failed"):
        await service.chat("user-a", "hello")

    assert emotion.calls == []
    assert get_emotion_execution_context() is None


@pytest.mark.anyio
async def test_assistant_save_failure_does_not_commit_candidate() -> None:
    events = []
    candidate = EmotionState(user_id="user-a")
    emotion = RecordingEmotionService(events)
    conversation = RecordingConversationService(
        events,
        fail_role="assistant",
        error=RuntimeError("assistant save failed"),
    )
    service = build_service(
        events,
        conversation=conversation,
        agent=CandidateAgent(candidate, events=events),
        emotion=emotion,
    )

    with pytest.raises(RuntimeError, match="assistant save failed"):
        await service.chat("user-a", "hello")

    assert emotion.calls == []
    assert get_emotion_execution_context() is None


@pytest.mark.anyio
async def test_commit_failure_is_fail_open(caplog) -> None:
    events = []
    candidate = EmotionState(user_id="user-a")
    emotion = RecordingEmotionService(
        events,
        error=RuntimeError("write failed"),
    )
    service = build_service(
        events,
        agent=CandidateAgent(candidate, events=events),
        emotion=emotion,
    )

    result = await service.chat("user-a", "hello")

    assert result.reply == "agent reply"
    assert "Companion emotion update failed for user user-a" in caplog.text
