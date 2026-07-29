import asyncio
from datetime import UTC
from uuid import UUID

import pytest

from app.core.llm import LLMProvider, LLMResponse
from app.modules.llm import LLMService, MockLLMProvider


def test_mock_llm_provider_implements_protocol():
    provider = MockLLMProvider()

    assert isinstance(provider, LLMProvider)


def test_mock_llm_provider_returns_default_response():
    provider = MockLLMProvider()

    response = asyncio.run(provider.generate("prompt"))

    assert provider.last_prompt == "prompt"
    assert response.content == "mock response"
    assert response.provider == "mock"
    assert response.model is None
    assert UUID(response.response_id).version == 4
    assert response.created_at.tzinfo is UTC


def test_mock_llm_provider_preserves_prompt_and_configuration():
    provider = MockLLMProvider(
        content="configured response",
        provider="test-provider",
        model="test-model",
    )

    response = asyncio.run(provider.generate(" exact prompt "))

    assert provider.last_prompt == " exact prompt "
    assert response.content == "configured response"
    assert response.provider == "test-provider"
    assert response.model == "test-model"


def test_mock_llm_provider_creates_fresh_response_snapshots():
    async def generate_twice():
        provider = MockLLMProvider(content="same")
        return (
            await provider.generate("prompt"),
            await provider.generate("prompt"),
        )

    first, second = asyncio.run(generate_twice())

    assert first.content == second.content
    assert first.provider == second.provider
    assert first.model == second.model
    assert first.response_id != second.response_id


def test_llm_service_delegates_exact_prompt_and_response():
    expected = LLMResponse(
        content="provider response",
        provider="recording",
    )

    class RecordingProvider:
        def __init__(self):
            self.prompt: str | None = None

        async def generate(self, prompt: str) -> LLMResponse:
            self.prompt = prompt
            return expected

    provider = RecordingProvider()
    service = LLMService(provider)

    result = asyncio.run(service.generate(" exact prompt "))

    assert provider.prompt == " exact prompt "
    assert result is expected


def test_llm_service_passes_empty_prompt_without_validation():
    provider = MockLLMProvider()
    service = LLMService(provider)

    asyncio.run(service.generate(""))

    assert provider.last_prompt == ""


def test_llm_service_propagates_provider_exception_unchanged():
    error = RuntimeError("provider failed")

    class FailingProvider:
        async def generate(self, prompt: str) -> LLMResponse:
            raise error

    service = LLMService(FailingProvider())

    with pytest.raises(RuntimeError) as exc_info:
        asyncio.run(service.generate("prompt"))

    assert exc_info.value is error
