import pytest

from app.core.context.conversation_context import ConversationContext
from app.core.orchestrator.orchestrator import ConversationOrchestrator


class RecordingIntelligence:
    def __init__(self, events):
        self.events = events

    def process(self, user_id, text):
        self.events.append(("extract", user_id, text))
        return []


class RecordingMemory:
    def __init__(self, events):
        self.events = events

    async def retrieve(self, user_id, query):
        self.events.append(("retrieve", user_id, query))
        return ["[preference] 我喜欢猫"]

    async def retrieve_all(self, user_id):
        return []


class RecordingLLM:
    def __init__(self, events):
        self.events = events

    async def generate(self, prompt):
        self.events.append(("llm", prompt))
        return "reply"


class Output:
    async def send(self, message):
        return None


@pytest.mark.anyio
async def test_orchestrator_extracts_stores_then_retrieves_before_llm():
    events = []
    orchestrator = ConversationOrchestrator(
        memory=RecordingMemory(events),
        memory_intelligence=RecordingIntelligence(events),
        llm=RecordingLLM(events),
        output=Output(),
    )

    await orchestrator.handle(ConversationContext(user_id="u1", message="我喜欢猫"))

    assert [event[0] for event in events] == ["extract", "retrieve", "llm"]


@pytest.mark.anyio
async def test_memory_intelligence_failure_does_not_break_chat():
    class BrokenIntelligence:
        def process(self, user_id, text):
            raise RuntimeError("extractor unavailable")

    events = []
    orchestrator = ConversationOrchestrator(
        memory=RecordingMemory(events),
        memory_intelligence=BrokenIntelligence(),
        llm=RecordingLLM(events),
        output=Output(),
    )

    result = await orchestrator.handle(
        ConversationContext(user_id="u1", message="hello")
    )

    assert result == "reply"
