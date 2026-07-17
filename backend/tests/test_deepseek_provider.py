import pytest

from app.core.config.settings import Settings
from app.infrastructure.http.client import HTTPClient
from app.plugins.llm.deepseek import DeepSeekLLM


@pytest.mark.anyio
async def test_deepseek_provider():

    settings = Settings(
        deepseek_api_key="test-key"
    )

    client = HTTPClient()

    llm = DeepSeekLLM(
        settings,
        client,
    )

    result = await llm.generate(
        "hello"
    )

    assert result == "deepseek response"