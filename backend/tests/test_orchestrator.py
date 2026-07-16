import pytest

from app.core.context.conversation_context import ConversationContext
from app.core.orchestrator.orchestrator import ConversationOrchestrator
from app.core.contracts.memory import MemoryProvider
from app.core.contracts.llm import LLMProvider
from app.core.contracts.output import OutputAdapter


class FakeMemory(MemoryProvider):

    async def retrieve(
        self,
        user_id: str,
        query: str,
    ) -> list[str]:
        return ["user likes AI"]


class FakeLLM(LLMProvider):

    async def generate(
        self,
        prompt: str,
    ) -> str:
        return "hello from llm"


class FakeOutput(OutputAdapter):

    def __init__(self):
        self.result = None

    async def send(
        self,
        content: str,
    ) -> None:
        self.result = content


@pytest.mark.anyio
async def test_orchestrator_flow():

    output = FakeOutput()

    orchestrator = ConversationOrchestrator(
        memory=FakeMemory(),
        llm=FakeLLM(),
        output=output,
    )

    context = ConversationContext(
        user_id="001",
        message="hello",
    )

    result = await orchestrator.handle(context)

    assert result == "hello from llm"

    assert context.memories == [
        "user likes AI"
    ]

    assert output.result == "hello from llm"