import pytest

from app.core.runtime.builder import build_runtime
from app.modules.context import ContextAssembler


@pytest.fixture(autouse=True)
def mock_llm_provider(monkeypatch):
    """
    Force tests to use MockLLM.

    Tests should not call real LLM providers.
    """
    monkeypatch.setenv(
        "LLM_PROVIDER",
        "mock",
    )


@pytest.mark.anyio
async def test_runtime_chat():

    runtime = build_runtime()

    result = await runtime.chat(
        user_id="001",
        message="hello",
    )

    assert result == "mock response"


@pytest.mark.anyio
async def test_default_agent_runtime_runs_with_context_assembler():
    runtime = build_runtime()

    result = await runtime.agent_chat(
        user_id="agent-user",
        message="hello agent",
    )

    assert result == "mock response"


def test_runtime_injects_context_assembler_with_shared_providers():
    runtime = build_runtime()

    assembler = runtime.orchestrator.context_assembler

    assert isinstance(assembler, ContextAssembler)
    assert assembler.memory is runtime.orchestrator.memory
    assert assembler.personality is runtime.orchestrator.personality
    assert assembler.relationship is runtime.orchestrator.relationship
    assert assembler.emotion is runtime.orchestrator.emotion
    assert assembler.conversation is runtime.orchestrator.conversation
