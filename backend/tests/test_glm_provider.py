import asyncio

import pytest

from app.core.llm import LLMProvider
from app.modules.llm import GLMProvider, LLMService


class RecordingHTTPClient:
    def __init__(
        self,
        response: dict | Exception,
    ):
        self.response = response
        self.calls: list[dict[str, object]] = []

    async def post(
        self,
        url: str,
        *,
        headers=None,
        json=None,
        timeout=30,
    ):
        self.calls.append(
            {
                "url": url,
                "headers": headers,
                "json": json,
                "timeout": timeout,
            }
        )
        if isinstance(self.response, Exception):
            raise self.response
        return self.response


def successful_response(content: str = "GLM response") -> dict:
    return {
        "choices": [
            {
                "message": {
                    "content": content,
                }
            }
        ]
    }


def test_glm_provider_implements_llm_provider_protocol():
    provider = GLMProvider(
        api_key="test-key",
        model="test-model",
        client=RecordingHTTPClient(successful_response()),
    )

    assert isinstance(provider, LLMProvider)


def test_glm_provider_builds_official_chat_completion_request():
    client = RecordingHTTPClient(successful_response())
    provider = GLMProvider(
        api_key="test-key",
        model="test-model",
        client=client,
        timeout=17,
    )

    asyncio.run(provider.generate(" exact prompt "))

    assert client.calls == [
        {
            "url": (
                "https://open.bigmodel.cn/api/paas/v4/"
                "chat/completions"
            ),
            "headers": {
                "Authorization": "Bearer test-key",
                "Content-Type": "application/json",
            },
            "json": {
                "model": "test-model",
                "messages": [
                    {
                        "role": "user",
                        "content": " exact prompt ",
                    }
                ],
            },
            "timeout": 17,
        }
    ]


def test_glm_provider_maps_response_to_llm_response():
    provider = GLMProvider(
        api_key="test-key",
        model="test-model",
        client=RecordingHTTPClient(
            successful_response("hello from GLM")
        ),
    )

    response = asyncio.run(provider.generate("prompt"))

    assert response.content == "hello from GLM"
    assert response.provider == "glm"
    assert response.model == "test-model"


def test_glm_provider_works_through_unchanged_llm_service():
    provider = GLMProvider(
        api_key="test-key",
        model="test-model",
        client=RecordingHTTPClient(
            successful_response("service response")
        ),
    )
    service = LLMService(provider)

    response = asyncio.run(service.generate("prompt"))

    assert response.content == "service response"
    assert response.provider == "glm"


def test_glm_provider_rejects_empty_key_before_http_call():
    client = RecordingHTTPClient(successful_response())
    provider = GLMProvider(
        api_key="",
        model="test-model",
        client=client,
    )

    with pytest.raises(
        RuntimeError,
        match="^GLM_API_KEY is not configured$",
    ):
        asyncio.run(provider.generate("prompt"))

    assert client.calls == []


@pytest.mark.parametrize(
    "error",
    [
        RuntimeError("http failed"),
        ValueError("invalid json"),
    ],
)
def test_glm_provider_propagates_http_client_errors_unchanged(
    error: Exception,
):
    provider = GLMProvider(
        api_key="test-key",
        model="test-model",
        client=RecordingHTTPClient(error),
    )

    with pytest.raises(type(error)) as exc_info:
        asyncio.run(provider.generate("prompt"))

    assert exc_info.value is error


@pytest.mark.parametrize(
    ("response", "missing_key"),
    [
        ({}, "choices"),
        ({"choices": [{}]}, "message"),
        ({"choices": [{"message": {}}]}, "content"),
    ],
)
def test_glm_provider_propagates_missing_response_fields(
    response: dict,
    missing_key: str,
):
    provider = GLMProvider(
        api_key="test-key",
        model="test-model",
        client=RecordingHTTPClient(response),
    )

    with pytest.raises(KeyError, match=missing_key):
        asyncio.run(provider.generate("prompt"))


def test_glm_provider_propagates_invalid_response_container_type():
    provider = GLMProvider(
        api_key="test-key",
        model="test-model",
        client=RecordingHTTPClient({"choices": 1}),
    )

    with pytest.raises(TypeError):
        asyncio.run(provider.generate("prompt"))
