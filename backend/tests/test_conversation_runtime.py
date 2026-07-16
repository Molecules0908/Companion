import pytest

from app.core.context.conversation_context import ConversationContext
from app.core.orchestrator.orchestrator import ConversationOrchestrator

from app.core.contracts.llm import LLMProvider
from app.core.contracts.output import OutputAdapter

from app.modules.memory.store import MemoryStore
from app.modules.memory.service import MemoryService
from app.modules.memory.provider import InMemoryMemoryProvider


class FakeLLM(LLMProvider):

    def __init__(self):
        self.prompt = ""

    async def generate(
        self,
        prompt: str,
    ) -> str:
        self.prompt = prompt
        return "response"


class FakeOutput(OutputAdapter):

    def __init__(self):
        self.output = ""

    async def send(
        self,
        content: str,
    ) -> None:
        self.output = content


@pytest.mark.anyio
async def test_full_conversation_runtime():

    store = MemoryStore()

    service = MemoryService(
        store
    )

    service.remember(
        "User likes AI"
    )

    memory = InMemoryMemoryProvider(
        service
    )

    llm = FakeLLM()

    output = FakeOutput()

    orchestrator = ConversationOrchestrator(
        memory=memory,
        llm=llm,
        output=output,
    )

    context = ConversationContext(
        user_id="001",
        message="AI",
    )

    result = await orchestrator.handle(
        context
    )

    assert result == "response"

    assert context.memories == [
        "User likes AI"
    ]

    assert "User likes AI" in llm.prompt

    assert output.output == "response"