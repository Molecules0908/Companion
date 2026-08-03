import pytest

from app.core.companion import CompanionProfile
from app.core.context.conversation_context import ConversationContext
from app.core.orchestrator.orchestrator import ConversationOrchestrator
from app.modules.relationship.models import RelationshipState


class RecordingMemory:
    def __init__(self, events) -> None:
        self.events = events

    async def retrieve(self, user_id, query):
        self.events.append("memory")
        return ["user likes concise replies"]

    async def retrieve_all(self, user_id):
        self.events.append("memory")
        return ["user likes concise replies"]


class Output:
    async def send(self, message):
        return None


class LLM:
    def __init__(self, events) -> None:
        self.events = events
        self.prompt = ""

    async def generate(self, prompt):
        self.events.append("llm")
        self.prompt = prompt
        return "reply"


@pytest.mark.anyio
async def test_runtime_retrieves_memory_relationship_then_personality() -> None:
    events = []
    relationship_state = RelationshipState(
        user_id="user-a",
        familiarity=0.6,
        trust=0.4,
        affection=0.3,
        interaction_count=12,
    )

    class Relationship:
        def get_relationship(self, user_id):
            events.append("relationship")
            return relationship_state

    class Personality:
        def get_personality(self, user_id):
            events.append("personality")
            return CompanionProfile(
                name="Companion",
                personality="warm",
                speaking_style="friendly",
            )

    llm = LLM(events)
    orchestrator = ConversationOrchestrator(
        memory=RecordingMemory(events),
        relationship=Relationship(),
        personality=Personality(),
        llm=llm,
        output=Output(),
    )

    result = await orchestrator.handle(
        ConversationContext(user_id="user-a", message="hello")
    )

    assert result == "reply"
    assert events == ["memory", "relationship", "personality", "llm"]
    assert "Relevant memory:\nuser likes concise replies" in llm.prompt
    assert "Relationship:\nFamiliarity: 0.6" in llm.prompt
    assert "Interaction Count: 12" in llm.prompt
    assert "Personality:" in llm.prompt


@pytest.mark.anyio
async def test_relationship_failure_is_fail_open() -> None:
    events = []

    class BrokenRelationship:
        def get_relationship(self, user_id):
            events.append("relationship")
            raise RuntimeError("relationship unavailable")

    class Personality:
        def get_personality(self, user_id):
            events.append("personality")
            return None

    llm = LLM(events)
    orchestrator = ConversationOrchestrator(
        memory=RecordingMemory(events),
        relationship=BrokenRelationship(),
        personality=Personality(),
        llm=llm,
        output=Output(),
    )

    result = await orchestrator.handle(
        ConversationContext(user_id="user-a", message="hello")
    )

    assert result == "reply"
    assert events == ["memory", "relationship", "personality", "llm"]
    assert "user likes concise replies" in llm.prompt


@pytest.mark.anyio
async def test_relationship_context_builder_failure_is_fail_open() -> None:
    events = []

    class Relationship:
        def get_relationship(self, user_id):
            events.append("relationship")
            return RelationshipState(user_id=user_id)

    class BrokenBuilder:
        def build(self, state):
            raise RuntimeError("context failed")

    llm = LLM(events)
    orchestrator = ConversationOrchestrator(
        memory=RecordingMemory(events),
        relationship=Relationship(),
        relationship_context_builder=BrokenBuilder(),
        llm=llm,
        output=Output(),
    )

    result = await orchestrator.handle(
        ConversationContext(user_id="user-a", message="hello")
    )

    assert result == "reply"
    assert events == ["memory", "relationship", "llm"]
