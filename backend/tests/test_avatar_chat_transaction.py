import pytest

from app.core.avatar import AvatarState
from app.core.avatar.execution_context import set_avatar_candidate
from app.core.companion import CompanionProfile
from app.modules.conversation.chat import ChatService
from tests.test_chat_service import (
    RecordingAgentController,
    RecordingCompanionService,
    RecordingConversationService,
)


class CandidateAgent(RecordingAgentController):
    async def run(self, **kwargs):
        candidate = AvatarState(
            status="idle",
            expression="happy",
            action="celebrating",
            avatar_id="avatar-a",
        )
        set_avatar_candidate(candidate, baseline_updated_at=None)
        return await super().run(**kwargs)


class AvatarService:
    def __init__(self, events=None, error=None):
        self.events = events
        self.error = error
        self.calls = []

    def commit_candidate(self, candidate, **kwargs):
        self.calls.append((candidate, kwargs))
        if self.events is not None:
            self.events.append(("avatar", candidate.expression))
        if self.error:
            raise self.error
        return candidate


def make_service(events, avatar_service, conversation=None, agent=None):
    profile = CompanionProfile(
        name="Nova", personality="warm", speaking_style="friendly"
    )
    return ChatService(
        conversation or RecordingConversationService(events),
        agent or CandidateAgent(events=events),
        RecordingCompanionService(profile, events),
        profile.companion_id,
        avatar_id="avatar-a",
        avatar_service=avatar_service,
    )


@pytest.mark.anyio
async def test_avatar_candidate_commits_after_assistant_save():
    events = []
    avatar_service = AvatarService(events)
    service = make_service(events, avatar_service)

    result = await service.chat("user-a", "hello")

    assert result.avatar_state.expression == "happy"
    assert len(avatar_service.calls) == 1
    assert events[-2:] == [("save", "assistant"), ("avatar", "happy")]


@pytest.mark.anyio
async def test_assistant_save_failure_does_not_commit_avatar():
    events = []
    avatar_service = AvatarService()
    service = make_service(
        events,
        avatar_service,
        conversation=RecordingConversationService(
            events,
            fail_role="assistant",
            error=RuntimeError("assistant save failed"),
        ),
    )

    with pytest.raises(RuntimeError, match="assistant save failed"):
        await service.chat("user-a", "hello")

    assert avatar_service.calls == []


@pytest.mark.anyio
async def test_agent_failure_does_not_commit_avatar():
    events = []
    avatar_service = AvatarService()
    service = make_service(
        events,
        avatar_service,
        agent=RecordingAgentController(
            events=events,
            error=RuntimeError("agent failed"),
        ),
    )

    with pytest.raises(RuntimeError, match="agent failed"):
        await service.chat("user-a", "hello")

    assert avatar_service.calls == []


@pytest.mark.anyio
async def test_avatar_commit_failure_is_fail_open(caplog):
    events = []
    service = make_service(
        events,
        AvatarService(error=RuntimeError("avatar write failed")),
    )

    result = await service.chat("user-a", "hello")

    assert result.reply == "agent reply"
    assert "Avatar update failed for avatar avatar-a" in caplog.text


@pytest.mark.anyio
async def test_invalid_avatar_context_configuration_is_fail_open(caplog):
    events = []
    profile = CompanionProfile(
        name="Nova", personality="warm", speaking_style="friendly"
    )
    service = ChatService(
        RecordingConversationService(events),
        RecordingAgentController(events=events),
        RecordingCompanionService(profile, events),
        profile.companion_id,
        avatar_id=" ",
    )

    result = await service.chat("user-a", "hello")

    assert result.reply == "agent reply"
    assert "Avatar request context is unavailable" in caplog.text
