import asyncio
from uuid import UUID

import pytest

from app.core.avatar import AvatarLifecycleState, AvatarState
from app.core.avatar.execution_context import (
    get_avatar_execution_context,
    update_avatar_execution_state,
)
from app.core.avatar.lifecycle_context import (
    get_avatar_lifecycle_context,
)
from app.core.conversation import ChatResult, ConversationMessage
from app.core.companion import CompanionProfile
from app.core.companion.execution_context import (
    get_companion_execution_context,
)
from app.core.memory import MemoryCandidate
from app.core.emotion import EmotionState
from app.modules.conversation.chat import ChatService


class RecordingConversationService:
    def __init__(
        self,
        events: list[object],
        *,
        fail_role: str | None = None,
        error: Exception | None = None,
    ) -> None:
        self.events = events
        self.fail_role = fail_role
        self.error = error
        self.calls: list[tuple[str, str, str]] = []
        self.messages: list[ConversationMessage] = []

    def create_message(
        self,
        user_id: str,
        role: str,
        content: str,
        conversation_id: str | None = None,
    ) -> ConversationMessage:
        self.calls.append((user_id, role, content))
        self.events.append(("save", role))
        if role == self.fail_role and self.error is not None:
            raise self.error
        message = ConversationMessage(
            user_id=user_id,
            role=role,
            content=content,
            **(
                {"conversation_id": conversation_id}
                if conversation_id is not None
                else {}
            ),
        )
        self.messages.append(message)
        return message


class RecordingAgentController:
    def __init__(
        self,
        *,
        reply: str = "agent reply",
        error: Exception | None = None,
        avatar_state: AvatarState | None = None,
        events: list[object],
    ) -> None:
        self.reply = reply
        self.error = error
        self.avatar_state = avatar_state
        self.events = events
        self.calls: list[dict[str, str]] = []
        self.lifecycle_states: list[
            AvatarLifecycleState | None
        ] = []

    async def run(
        self,
        *,
        user_id: str,
        conversation_id: str,
        message: str,
        current_message_id: str | None = None,
        emotion_state: EmotionState | None = None,
    ) -> str:
        context = get_companion_execution_context()
        lifecycle_context = get_avatar_lifecycle_context()
        self.lifecycle_states.append(
            lifecycle_context.current_state
            if lifecycle_context is not None
            else None
        )
        self.events.append(
            (
                "agent",
                context.profile.name
                if context is not None
                else None,
            )
        )
        self.calls.append(
            {
                "user_id": user_id,
                "conversation_id": conversation_id,
                "message": message,
                "current_message_id": current_message_id,
                "emotion_state": emotion_state,
            }
        )
        if self.error is not None:
            raise self.error
        if self.avatar_state is not None:
            update_avatar_execution_state(self.avatar_state)
        return self.reply


class RecordingCompanionService:
    def __init__(
        self,
        profile: CompanionProfile | None,
        events: list[object],
    ) -> None:
        self.profile = profile
        self.events = events
        self.ids: list[str] = []

    def get_companion(
        self,
        companion_id: str,
    ) -> CompanionProfile:
        self.ids.append(companion_id)
        self.events.append(("load", companion_id))
        if self.profile is None:
            raise KeyError(companion_id)
        return self.profile


class RecordingMemoryExtractor:
    def __init__(
        self,
        candidates: list[MemoryCandidate] | None = None,
        *,
        error: Exception | None = None,
        events: list[object],
    ) -> None:
        self.candidates = list(candidates or [])
        self.error = error
        self.events = events
        self.calls: list[tuple[str, str]] = []

    def extract(
        self,
        message: str,
        user_id: str,
    ) -> list[MemoryCandidate]:
        self.calls.append((message, user_id))
        self.events.append(("extract", message, user_id))
        if self.error is not None:
            raise self.error
        return list(self.candidates)


class RecordingEmotionDetector:
    def __init__(
        self,
        state: EmotionState,
        *,
        events: list[object],
        error: Exception | None = None,
    ) -> None:
        self.state = state
        self.events = events
        self.error = error
        self.messages: list[str] = []

    def detect(self, message: str) -> EmotionState:
        self.messages.append(message)
        self.events.append(("emotion", message))
        if self.error is not None:
            raise self.error
        return self.state


class RecordingMemoryService:
    def __init__(
        self,
        *,
        events: list[object],
        fail_key: str | None = None,
        error: Exception | None = None,
    ) -> None:
        self.events = events
        self.fail_key = fail_key
        self.error = error
        self.calls: list[dict[str, str]] = []

    def create_memory(
        self,
        user_id: str,
        key: str,
        value: str,
        category: str,
    ):
        values = {
            "user_id": user_id,
            "key": key,
            "value": value,
            "category": category,
        }
        self.calls.append(values)
        self.events.append(("memory", key))
        if key == self.fail_key and self.error is not None:
            raise self.error
        return values


class RecordingRelationshipService:
    def __init__(self, events, error=None) -> None:
        self.events = events
        self.error = error
        self.calls = []

    def record_interaction(self, user_id):
        self.calls.append(user_id)
        self.events.append(("relationship", user_id))
        if self.error is not None:
            raise self.error


def _record_lifecycle_transitions(monkeypatch):
    import app.modules.conversation.chat as chat_module

    transitions = []
    original = getattr(
        chat_module,
        "transition_avatar_lifecycle",
        lambda state: None,
    )

    def record(state):
        transitions.append(state)
        original(state)

    monkeypatch.setattr(
        chat_module,
        "transition_avatar_lifecycle",
        record,
        raising=False,
    )
    return transitions


@pytest.mark.anyio
async def test_chat_saves_user_and_assistant_messages():
    events: list[object] = []
    profile = CompanionProfile(
        name="Nova",
        personality="patient",
        speaking_style="warm",
    )
    conversation = RecordingConversationService(events)
    agent = RecordingAgentController(
        reply="Hello back",
        events=events,
    )
    companion = RecordingCompanionService(profile, events)
    service = ChatService(
        conversation,
        agent,
        companion,
        profile.companion_id,
    )

    result = await service.chat("user-a", "Hello")

    assert isinstance(result, ChatResult)
    assert result.reply == "Hello back"
    assert result.avatar_state == AvatarState.default()
    assert tuple(
        event.state for event in result.lifecycle_events
    ) == (
        AvatarLifecycleState.LISTENING,
        AvatarLifecycleState.THINKING,
        AvatarLifecycleState.SPEAKING,
        AvatarLifecycleState.IDLE,
    )
    assert UUID(result.conversation_id).version == 4
    assert conversation.calls == [
        ("user-a", "user", "Hello"),
        ("user-a", "assistant", "Hello back"),
    ]
    assert len(agent.calls) == 1
    assert agent.lifecycle_states == [
        AvatarLifecycleState.THINKING
    ]
    assert agent.calls[0]["user_id"] == "user-a"
    assert agent.calls[0]["message"] == "Hello"
    assert (
        agent.calls[0]["current_message_id"]
        == conversation.messages[0].message_id
    )
    assert all(
        message.conversation_id == result.conversation_id
        for message in conversation.messages
    )
    assert (
        UUID(agent.calls[0]["conversation_id"]).version
        == 4
    )
    assert companion.ids == [profile.companion_id]
    assert events == [
        ("save", "user"),
        ("load", profile.companion_id),
        ("agent", "Nova"),
        ("save", "assistant"),
    ]
    assert get_companion_execution_context() is None
    assert get_avatar_execution_context() is None
    assert get_avatar_lifecycle_context() is None


@pytest.mark.anyio
async def test_chat_returns_request_avatar_state_and_resets_context():
    events: list[object] = []
    profile = CompanionProfile(
        name="Nova",
        personality="patient",
        speaking_style="warm",
    )
    avatar_state = AvatarState(
        status="idle",
        expression="happy",
        action="wave",
    )
    service = ChatService(
        RecordingConversationService(events),
        RecordingAgentController(
            events=events,
            avatar_state=avatar_state,
        ),
        RecordingCompanionService(profile, events),
        profile.companion_id,
    )

    result = await service.chat("user-a", "I am happy")

    assert result.avatar_state is avatar_state
    assert get_avatar_execution_context() is None


@pytest.mark.anyio
async def test_chat_reuses_explicit_conversation_id():
    events: list[object] = []
    profile = CompanionProfile(
        name="Nova",
        personality="patient",
        speaking_style="warm",
    )
    conversation = RecordingConversationService(events)
    agent = RecordingAgentController(events=events)
    service = ChatService(
        conversation,
        agent,
        RecordingCompanionService(profile, events),
        profile.companion_id,
    )

    result = await service.chat(
        "user-a",
        "Continue",
        conversation_id="conversation-existing",
    )

    assert result.conversation_id == "conversation-existing"
    assert agent.calls[0]["conversation_id"] == (
        "conversation-existing"
    )
    assert {
        message.conversation_id
        for message in conversation.messages
    } == {"conversation-existing"}


@pytest.mark.anyio
async def test_chat_detects_and_passes_current_user_emotion():
    events: list[object] = []
    profile = CompanionProfile(
        name="Nova",
        personality="patient",
        speaking_style="warm",
    )
    state = EmotionState(
        emotion="tired",
        intensity=1.0,
    )
    detector = RecordingEmotionDetector(
        state,
        events=events,
    )
    agent = RecordingAgentController(events=events)
    service = ChatService(
        RecordingConversationService(events),
        agent,
        RecordingCompanionService(profile, events),
        profile.companion_id,
        emotion_detector=detector,
    )

    result = await service.chat("user-a", "今天很累")

    assert result.reply == "agent reply"
    assert detector.messages == ["今天很累"]
    assert agent.calls[0]["emotion_state"] is state
    assert events == [
        ("save", "user"),
        ("emotion", "今天很累"),
        ("load", profile.companion_id),
        ("agent", "Nova"),
        ("save", "assistant"),
    ]


@pytest.mark.anyio
async def test_emotion_detector_failure_is_logged_and_chat_continues(
    caplog,
):
    events: list[object] = []
    profile = CompanionProfile(
        name="Nova",
        personality="patient",
        speaking_style="warm",
    )
    error = RuntimeError("emotion failed")
    detector = RecordingEmotionDetector(
        EmotionState(
            emotion="neutral",
            intensity=0.0,
        ),
        events=events,
        error=error,
    )
    agent = RecordingAgentController(events=events)
    service = ChatService(
        RecordingConversationService(events),
        agent,
        RecordingCompanionService(profile, events),
        profile.companion_id,
        emotion_detector=detector,
    )

    result = await service.chat("user-a", "Hello")

    assert result.reply == "agent reply"
    assert agent.calls[0]["emotion_state"] is None
    assert "Emotion detection failed for user user-a" in (
        caplog.text
    )


@pytest.mark.anyio
async def test_chat_extracts_and_saves_memory_before_agent():
    events: list[object] = []
    profile = CompanionProfile(
        name="Nova",
        personality="patient",
        speaking_style="warm",
    )
    candidate = MemoryCandidate(
        key="name",
        value="黄郝辉",
        category="profile",
    )
    extractor = RecordingMemoryExtractor(
        [candidate],
        events=events,
    )
    memory = RecordingMemoryService(events=events)
    service = ChatService(
        RecordingConversationService(events),
        RecordingAgentController(events=events),
        RecordingCompanionService(profile, events),
        profile.companion_id,
        memory_extractor=extractor,
        memory_service=memory,
    )

    reply = await service.chat("user-a", "我叫黄郝辉")

    assert reply.reply == "agent reply"
    assert extractor.calls == [("我叫黄郝辉", "user-a")]
    assert memory.calls == [
        {
            "user_id": "user-a",
            "key": "name",
            "value": "黄郝辉",
            "category": "profile",
        }
    ]
    assert events == [
        ("save", "user"),
        ("extract", "我叫黄郝辉", "user-a"),
        ("memory", "name"),
        ("load", profile.companion_id),
        ("agent", "Nova"),
        ("save", "assistant"),
    ]


@pytest.mark.anyio
async def test_extractor_failure_is_logged_and_chat_continues(
    caplog,
):
    events: list[object] = []
    profile = CompanionProfile(
        name="Nova",
        personality="patient",
        speaking_style="warm",
    )
    error = RuntimeError("extract failed")
    extractor = RecordingMemoryExtractor(
        error=error,
        events=events,
    )
    memory = RecordingMemoryService(events=events)
    service = ChatService(
        RecordingConversationService(events),
        RecordingAgentController(events=events),
        RecordingCompanionService(profile, events),
        profile.companion_id,
        memory_extractor=extractor,
        memory_service=memory,
    )

    reply = await service.chat("user-a", "Hello")

    assert reply.reply == "agent reply"
    assert memory.calls == []
    assert "Memory extraction failed for user user-a" in caplog.text
    assert events == [
        ("save", "user"),
        ("extract", "Hello", "user-a"),
        ("load", profile.companion_id),
        ("agent", "Nova"),
        ("save", "assistant"),
    ]


@pytest.mark.anyio
async def test_memory_save_failure_propagates_before_agent(
    monkeypatch,
):
    events: list[object] = []
    profile = CompanionProfile(
        name="Nova",
        personality="patient",
        speaking_style="warm",
    )
    candidates = [
        MemoryCandidate(
            key="name",
            value="黄郝辉",
            category="profile",
        ),
        MemoryCandidate(
            key="preference",
            value="简洁回答",
            category="preference",
        ),
    ]
    extractor = RecordingMemoryExtractor(
        candidates,
        events=events,
    )
    error = RuntimeError("memory save failed")
    memory = RecordingMemoryService(
        events=events,
        fail_key="preference",
        error=error,
    )
    conversation = RecordingConversationService(events)
    agent = RecordingAgentController(events=events)
    service = ChatService(
        conversation,
        agent,
        RecordingCompanionService(profile, events),
        profile.companion_id,
        memory_extractor=extractor,
        memory_service=memory,
    )
    transitions = _record_lifecycle_transitions(monkeypatch)

    with pytest.raises(RuntimeError) as exc_info:
        await service.chat("user-a", "Remember these")

    assert exc_info.value is error
    assert [call["key"] for call in memory.calls] == [
        "name",
        "preference",
    ]
    assert conversation.calls == [
        ("user-a", "user", "Remember these")
    ]
    assert agent.calls == []
    assert events == [
        ("save", "user"),
        ("extract", "Remember these", "user-a"),
        ("memory", "name"),
        ("memory", "preference"),
    ]
    assert transitions == [
        AvatarLifecycleState.LISTENING,
        AvatarLifecycleState.IDLE,
    ]


@pytest.mark.anyio
async def test_chat_failure_keeps_only_user_message(
    monkeypatch,
):
    events: list[object] = []
    profile = CompanionProfile(
        name="Nova",
        personality="patient",
        speaking_style="warm",
    )
    conversation = RecordingConversationService(events)
    error = RuntimeError("agent failed")
    agent = RecordingAgentController(
        error=error,
        events=events,
    )
    service = ChatService(
        conversation,
        agent,
        RecordingCompanionService(profile, events),
        profile.companion_id,
    )
    transitions = _record_lifecycle_transitions(monkeypatch)

    with pytest.raises(RuntimeError) as exc_info:
        await service.chat("user-a", "Hello")

    assert exc_info.value is error
    assert conversation.calls == [
        ("user-a", "user", "Hello")
    ]
    assert get_companion_execution_context() is None
    assert get_avatar_execution_context() is None
    assert get_avatar_lifecycle_context() is None
    assert transitions == [
        AvatarLifecycleState.LISTENING,
        AvatarLifecycleState.THINKING,
        AvatarLifecycleState.IDLE,
    ]


@pytest.mark.anyio
async def test_missing_companion_keeps_user_and_skips_agent(
    monkeypatch,
):
    events: list[object] = []
    conversation = RecordingConversationService(events)
    agent = RecordingAgentController(events=events)
    service = ChatService(
        conversation,
        agent,
        RecordingCompanionService(None, events),
        "missing",
    )
    transitions = _record_lifecycle_transitions(monkeypatch)

    with pytest.raises(KeyError, match="missing"):
        await service.chat("user-a", "Hello")

    assert conversation.calls == [
        ("user-a", "user", "Hello")
    ]
    assert agent.calls == []
    assert events == [
        ("save", "user"),
        ("load", "missing"),
    ]
    assert get_companion_execution_context() is None
    assert get_avatar_lifecycle_context() is None
    assert transitions == [
        AvatarLifecycleState.LISTENING,
        AvatarLifecycleState.IDLE,
    ]


@pytest.mark.anyio
async def test_chat_cancellation_resets_companion_context(
    monkeypatch,
):
    events: list[object] = []
    profile = CompanionProfile(
        name="Nova",
        personality="patient",
        speaking_style="warm",
    )
    conversation = RecordingConversationService(events)
    agent = RecordingAgentController(
        error=asyncio.CancelledError(),
        events=events,
    )
    service = ChatService(
        conversation,
        agent,
        RecordingCompanionService(profile, events),
        profile.companion_id,
    )
    transitions = _record_lifecycle_transitions(monkeypatch)

    with pytest.raises(asyncio.CancelledError):
        await service.chat("user-a", "Hello")

    assert conversation.calls == [
        ("user-a", "user", "Hello")
    ]
    assert get_companion_execution_context() is None
    assert get_avatar_execution_context() is None
    assert get_avatar_lifecycle_context() is None
    assert transitions == [
        AvatarLifecycleState.LISTENING,
        AvatarLifecycleState.THINKING,
        AvatarLifecycleState.IDLE,
    ]


@pytest.mark.anyio
async def test_assistant_save_failure_records_speaking_then_idle(
    monkeypatch,
):
    events: list[object] = []
    profile = CompanionProfile(
        name="Nova",
        personality="patient",
        speaking_style="warm",
    )
    error = RuntimeError("assistant save failed")
    conversation = RecordingConversationService(
        events,
        fail_role="assistant",
        error=error,
    )
    service = ChatService(
        conversation,
        RecordingAgentController(events=events),
        RecordingCompanionService(profile, events),
        profile.companion_id,
    )
    transitions = _record_lifecycle_transitions(monkeypatch)

    with pytest.raises(RuntimeError) as exc_info:
        await service.chat("user-a", "Hello")

    assert exc_info.value is error
    assert transitions == [
        AvatarLifecycleState.LISTENING,
        AvatarLifecycleState.THINKING,
        AvatarLifecycleState.SPEAKING,
        AvatarLifecycleState.IDLE,
    ]
    assert get_avatar_lifecycle_context() is None


@pytest.mark.anyio
async def test_successful_chat_records_relationship_once_after_assistant_save():
    events: list[object] = []
    profile = CompanionProfile(
        name="Nova",
        personality="patient",
        speaking_style="warm",
    )
    relationship = RecordingRelationshipService(events)
    service = ChatService(
        RecordingConversationService(events),
        RecordingAgentController(events=events),
        RecordingCompanionService(profile, events),
        profile.companion_id,
        relationship_service=relationship,
    )

    result = await service.chat("user-a", "Hello")

    assert result.reply == "agent reply"
    assert relationship.calls == ["user-a"]
    assert events[-2:] == [
        ("save", "assistant"),
        ("relationship", "user-a"),
    ]


@pytest.mark.anyio
async def test_agent_failure_does_not_update_relationship():
    events: list[object] = []
    profile = CompanionProfile(
        name="Nova",
        personality="patient",
        speaking_style="warm",
    )
    relationship = RecordingRelationshipService(events)
    service = ChatService(
        RecordingConversationService(events),
        RecordingAgentController(
            events=events,
            error=RuntimeError("agent failed"),
        ),
        RecordingCompanionService(profile, events),
        profile.companion_id,
        relationship_service=relationship,
    )

    with pytest.raises(RuntimeError, match="agent failed"):
        await service.chat("user-a", "Hello")

    assert relationship.calls == []


@pytest.mark.anyio
async def test_assistant_save_failure_does_not_update_relationship():
    events: list[object] = []
    profile = CompanionProfile(
        name="Nova",
        personality="patient",
        speaking_style="warm",
    )
    relationship = RecordingRelationshipService(events)
    service = ChatService(
        RecordingConversationService(
            events,
            fail_role="assistant",
            error=RuntimeError("assistant save failed"),
        ),
        RecordingAgentController(events=events),
        RecordingCompanionService(profile, events),
        profile.companion_id,
        relationship_service=relationship,
    )

    with pytest.raises(RuntimeError, match="assistant save failed"):
        await service.chat("user-a", "Hello")

    assert relationship.calls == []


@pytest.mark.anyio
async def test_relationship_update_failure_is_logged_and_chat_succeeds(caplog):
    events: list[object] = []
    profile = CompanionProfile(
        name="Nova",
        personality="patient",
        speaking_style="warm",
    )
    relationship = RecordingRelationshipService(
        events,
        error=RuntimeError("relationship write failed"),
    )
    service = ChatService(
        RecordingConversationService(events),
        RecordingAgentController(events=events),
        RecordingCompanionService(profile, events),
        profile.companion_id,
        relationship_service=relationship,
    )

    result = await service.chat("user-a", "Hello")

    assert result.reply == "agent reply"
    assert relationship.calls == ["user-a"]
    assert "Relationship update failed for user user-a" in caplog.text
