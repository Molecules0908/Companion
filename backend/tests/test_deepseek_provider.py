import pytest

from app.core.config.settings import Settings
from app.plugins.llm.deepseek import DeepSeekLLM


@pytest.mark.anyio
async def test_deepseek_provider():

    settings = Settings(
        deepseek_api_key="test-key"
    )

    llm = DeepSeekLLM(
        settings
    )

    result = await llm.generate(
        "hello"
    )

    assert result == "deepseek response"