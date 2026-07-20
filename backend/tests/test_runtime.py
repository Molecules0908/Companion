import pytest

from app.core.runtime.builder import build_runtime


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