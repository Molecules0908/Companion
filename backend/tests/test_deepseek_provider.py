import pytest

from app.core.config.settings import Settings
from app.plugins.llm.deepseek import DeepSeekLLM


class FakeHTTPClient:
    """
    Fake HTTP client for testing.
    """

    async def post(
        self,
        url: str,
        *,
        headers=None,
        json=None,
        timeout=30,
    ):
        return {
            "choices": [
                {
                    "message": {
                        "content": "hello from deepseek"
                    }
                }
            ]
        }


@pytest.mark.anyio
async def test_deepseek_provider():

    settings = Settings(
        deepseek_api_key="test-key"
    )

    client = FakeHTTPClient()

    llm = DeepSeekLLM(
        settings,
        client,
    )

    result = await llm.generate(
        "hello"
    )

    assert result == "hello from deepseek"