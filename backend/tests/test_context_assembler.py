from datetime import UTC, datetime

import pytest

from app.core.agent import AgentState
from app.core.agent.context_formatter import build_prompt_context
from app.core.companion import CompanionProfile
from app.core.companion.execution_context import (
    CompanionExecutionContext,
    bind_companion_execution_context,
    reset_companion_execution_context,
)
from app.core.contracts.memory import MemoryProvider
from app.core.conversation import ConversationMessage
from app.core.agent.models import FinalAnswer
from app.core.orchestrator.orchestrator import ConversationOrchestrator
from app.modules.context.assembler import ContextAssembler
from app.modules.emotion.state import EmotionState
from app.modules.relationship.models import RelationshipState


class RecordingMemory(MemoryProvider):
    def __init__(self) -> None:
        self.user_ids: list[str] = []
        self.calls: list[tuple[str, str]] = []

    async def retrieve(self, user_id: str, query: str) -> list[str]:
        self.calls.append((user_id, query))
        return ["user likes tea"]

    async def retrieve_all(self, user_id: str) -> list[str]:
        self.user_ids.append(user_id)
        return ["user likes tea"]


class RecordingRelationshipProvider:
    def __init__(self, state: RelationshipState) -> None:
        self.state = state
        self.user_ids: list[str] = []

    def get_relationship(self, user_id: str) -> RelationshipState:
        self.user_ids.append(user_id)
        return self.state


class RecordingEmotionProvider:
    def __init__(self, state: EmotionState) -> None:
        self.state = state
        self.user_ids: list[str] = []

    def get_emotion(self, user_id: str) -> EmotionState:
        self.user_ids.append(user_id)
        return self.state


class RecordingEmotionPolicy:
    def __init__(self, candidate: EmotionState) -> None:
        self.candidate = candidate
        self.calls: list[tuple[EmotionState, str, datetime]] = []

    def evaluate(
        self,
        state: EmotionState,
        message: str,
        now: datetime,
    ) -> EmotionState:
        self.calls.append((state, message, now))
        return self.candidate


class RecordingConversationProvider:
    def __init__(self, messages: list[ConversationMessage]) -> None:
        self.messages = messages
        self.calls: list[tuple[str, str, int, str | None]] = []

    def get_recent_messages(
        self,
        conversation_id: str,
        user_id: str,
        limit: int = 10,
        exclude_message_id: str | None = None,
    ) -> list[ConversationMessage]:
        self.calls.append(
            (conversation_id, user_id, limit, exclude_message_id)
        )
        return list(self.messages)


class RecordingBrain:
    def __init__(self) -> None:
        self.contexts = []

    async def reason(self, context):
        self.contexts.append(context)
        return FinalAnswer(response="Done")


class Output:
    async def send(self, content: str) -> None:
        del content


@pytest.mark.anyio
async def test_assemble_combines_current_runtime_context_sources():
    now = datetime(2026, 8, 5, tzinfo=UTC)
    profile = CompanionProfile(
        companion_id="companion-1",
        name="Momo",
        personality="warm and curious",
        speaking_style="friendly",
        behavior_rules=("Be supportive",),
    )
    relationship_state = RelationshipState(
        user_id="user-1",
        familiarity=0.4,
        trust=0.5,
        affection=0.6,
        interaction_count=3,
    )
    persisted_emotion = EmotionState(
        user_id="user-1",
        updated_at=now,
    )
    candidate_emotion = EmotionState(
        user_id="user-1",
        dominant_emotion="happy",
        valence=0.7,
        arousal=0.4,
        intensity=0.6,
        created_at=persisted_emotion.created_at,
        updated_at=now,
    )
    history = [
        ConversationMessage(
            conversation_id="conversation-1",
            user_id="user-1",
            role="assistant",
            content="Earlier reply",
        )
    ]
    memory = RecordingMemory()
    relationship = RecordingRelationshipProvider(relationship_state)
    emotion = RecordingEmotionProvider(persisted_emotion)
    emotion_policy = RecordingEmotionPolicy(candidate_emotion)
    conversation = RecordingConversationProvider(history)
    assembler = ContextAssembler(
        memory=memory,
        relationship=relationship,
        emotion=emotion,
        emotion_policy=emotion_policy,
        conversation=conversation,
        emotion_clock=lambda: now,
    )
    state = AgentState(
        user_id="user-1",
        conversation_id="conversation-1",
        user_message="Hello",
        current_message_id="message-1",
    )

    context = await assembler.assemble(state, profile=profile)

    assert context.user_id == "user-1"
    assert context.conversation_id == "conversation-1"
    assert context.message == "Hello"
    assert context.memories == ["user likes tea"]
    assert context.personality is not None
    assert context.personality.name == "Momo"
    assert context.personality.behavior_rules == ("Be supportive",)
    assert context.relationship is not None
    assert context.relationship.interaction_count == 3
    assert context.emotion is not None
    assert context.emotion.dominant_emotion == "happy"
    assert context.conversation_history == history
    assert context.tools == []
    assert context.observations == []
    assert memory.calls == [("user-1", "Hello")]
    assert memory.user_ids == []
    assert relationship.user_ids == ["user-1"]
    assert emotion.user_ids == ["user-1"]
    assert emotion_policy.calls == [(persisted_emotion, "Hello", now)]
    assert conversation.calls == [
        ("conversation-1", "user-1", 10, "message-1")
    ]


@pytest.mark.anyio
async def test_assemble_preserves_agent_state_and_supplied_context_fields():
    memory = RecordingMemory()
    assembler = ContextAssembler(memory=memory)
    state = AgentState(
        user_id="user-1",
        conversation_id="conversation-1",
        user_message="Hello",
    )

    context = await assembler.assemble(state)

    assert context.personality is None
    assert context.relationship is None
    assert context.emotion is None
    assert context.conversation_history == []
    assert context.memories == ["user likes tea"]
    assert memory.calls == [("user-1", "Hello")]
    assert memory.user_ids == []


@pytest.mark.anyio
async def test_assembler_path_matches_legacy_core_context_and_prompt():
    now = datetime(2026, 8, 5, tzinfo=UTC)
    profile = CompanionProfile(
        companion_id="companion-1",
        name="Momo",
        personality="warm and curious",
        speaking_style="friendly",
        behavior_rules=("Be supportive",),
    )
    relationship_state = RelationshipState(
        user_id="user-1",
        familiarity=0.4,
        trust=0.5,
        affection=0.6,
        interaction_count=3,
    )
    persisted_emotion = EmotionState(user_id="user-1", updated_at=now)
    candidate_emotion = EmotionState(
        user_id="user-1",
        dominant_emotion="happy",
        valence=0.7,
        arousal=0.4,
        intensity=0.6,
        created_at=persisted_emotion.created_at,
        updated_at=now,
    )
    history = [
        ConversationMessage(
            conversation_id="conversation-1",
            user_id="user-1",
            role="assistant",
            content="Earlier reply",
        )
    ]
    state = AgentState(
        user_id="user-1",
        conversation_id="conversation-1",
        user_message="Hello",
        current_message_id="message-1",
    )

    def dependencies():
        memory = RecordingMemory()
        relationship = RecordingRelationshipProvider(relationship_state)
        emotion = RecordingEmotionProvider(persisted_emotion)
        policy = RecordingEmotionPolicy(candidate_emotion)
        conversation = RecordingConversationProvider(history)
        return memory, relationship, emotion, policy, conversation

    old_dependencies = dependencies()
    new_dependencies = dependencies()
    old_brain = RecordingBrain()
    new_brain = RecordingBrain()
    old = ConversationOrchestrator(
        memory=old_dependencies[0],
        relationship=old_dependencies[1],
        emotion=old_dependencies[2],
        emotion_policy=old_dependencies[3],
        emotion_clock=lambda: now,
        conversation=old_dependencies[4],
        agent_brain=old_brain,
        llm=object(),
        output=Output(),
    )
    assembler = ContextAssembler(
        memory=new_dependencies[0],
        relationship=new_dependencies[1],
        emotion=new_dependencies[2],
        emotion_policy=new_dependencies[3],
        emotion_clock=lambda: now,
        conversation=new_dependencies[4],
    )
    new = ConversationOrchestrator(
        memory=new_dependencies[0],
        relationship=new_dependencies[1],
        emotion=new_dependencies[2],
        emotion_policy=new_dependencies[3],
        emotion_clock=lambda: now,
        conversation=new_dependencies[4],
        context_assembler=assembler,
        agent_brain=new_brain,
        llm=object(),
        output=Output(),
    )
    token = bind_companion_execution_context(
        CompanionExecutionContext(profile=profile)
    )
    try:
        await old.reason(state)
        await new.reason(state)
    finally:
        reset_companion_execution_context(token)

    old_context = old_brain.contexts[0]
    new_context = new_brain.contexts[0]
    assert new_context.personality == old_context.personality
    assert new_context.memories == old_context.memories
    assert new_context.relationship == old_context.relationship
    assert new_context.emotion == old_context.emotion
    assert new_context.conversation_history == old_context.conversation_history
    assert build_prompt_context(new_context) == build_prompt_context(old_context)
