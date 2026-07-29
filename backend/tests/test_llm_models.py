from dataclasses import FrozenInstanceError
from datetime import UTC
from uuid import UUID

import pytest

from app.core.llm import LLMResponse


def test_llm_response_has_uuid_utc_timestamp_and_configured_fields():
    response = LLMResponse(
        content="reply",
        provider="mock",
        model="model-a",
    )

    assert UUID(response.response_id).version == 4
    assert response.created_at.tzinfo is UTC
    assert response.content == "reply"
    assert response.provider == "mock"
    assert response.model == "model-a"


def test_llm_response_model_defaults_to_none():
    response = LLMResponse(content="reply", provider="mock")

    assert response.model is None


def test_llm_response_is_frozen():
    response = LLMResponse(content="reply", provider="mock")

    with pytest.raises(FrozenInstanceError):
        response.content = "changed"  # type: ignore[misc]


def test_llm_response_is_keyword_only():
    with pytest.raises(TypeError):
        LLMResponse("reply", "mock")  # type: ignore[misc]


def test_llm_response_instances_have_independent_ids():
    first = LLMResponse(content="reply", provider="mock")
    second = LLMResponse(content="reply", provider="mock")

    assert first.response_id != second.response_id
