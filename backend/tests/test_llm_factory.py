import pytest

from app.core.config.settings import Settings
from app.core.factory.llm_factory import LLMFactory
from app.infrastructure.http.client import HTTPClient
from app.plugins.llm.deepseek import DeepSeekLLM
from app.plugins.llm.mock import MockLLM


def test_create_deepseek_provider():

    settings = Settings(
        llm_provider="deepseek",
        deepseek_api_key="test-key",
    )

    client = HTTPClient()

    llm = LLMFactory.create(
        settings,
        client,
    )

    assert isinstance(
        llm,
        DeepSeekLLM,
    )


def test_create_mock_provider():

    settings = Settings(
        llm_provider="mock",
    )

    client = HTTPClient()

    llm = LLMFactory.create(
        settings,
        client,
    )

    assert isinstance(
        llm,
        MockLLM,
    )


def test_create_unknown_provider():

    settings = Settings(
        llm_provider="unknown",
    )

    client = HTTPClient()

    with pytest.raises(
        ValueError
    ):
        LLMFactory.create(
            settings,
            client,
        )