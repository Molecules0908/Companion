import pytest

from app.core.config.settings import Settings
from app.core.factory.llm_factory import LLMFactory
from app.infrastructure.http.client import HTTPClient
from app.plugins.llm.deepseek import DeepSeekLLM
from app.plugins.llm.mock import MockLLM


@pytest.mark.anyio
async def test_create_deepseek_provider():

    settings = Settings(
        deepseek_api_key="test-key"
    )

    client = HTTPClient()

    llm = LLMFactory.create(
        "deepseek",
        settings,
        client,
    )

    assert isinstance(
        llm,
        DeepSeekLLM,
    )


@pytest.mark.anyio
async def test_create_mock_provider():

    settings = Settings()

    client = HTTPClient()

    llm = LLMFactory.create(
        "mock",
        settings,
        client,
    )

    assert isinstance(
        llm,
        MockLLM,
    )


def test_create_unknown_provider():

    settings = Settings()

    client = HTTPClient()

    with pytest.raises(
        ValueError
    ):
        LLMFactory.create(
            "unknown",
            settings,
            client,
        )