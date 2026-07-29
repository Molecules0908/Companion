import asyncio

import pytest

from app.core.config.settings import Settings
from app.core.agent import AgentState, FinalAnswer
from app.core.runtime.builder import build_runtime
from app.modules.agent import AgentBrain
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


def make_settings(
    tmp_path,
    *,
    glm_api_key: str,
) -> Settings:
    return Settings(
        llm_provider="mock",
        glm_api_key=glm_api_key,
        glm_model="glm-test-model",
        timeout=19,
        task_database_path=str(tmp_path / "task.db"),
        memory_database_path=str(tmp_path / "memory.db"),
        conversation_database_path=str(
            tmp_path / "conversation.db"
        ),
        companion_database_path=str(
            tmp_path / "companion.db"
        ),
        vision_database_path=str(tmp_path / "vision.db"),
    )


def glm_response(content: str) -> dict:
    return {
        "choices": [
            {
                "message": {
                    "content": content,
                }
            }
        ]
    }


def test_builder_activates_agent_brain_for_configured_glm(
    tmp_path,
):
    client = RecordingHTTPClient(glm_response("GLM reply"))
    runtime = build_runtime(
        settings=make_settings(
            tmp_path,
            glm_api_key="test-key",
        ),
        http_client=client,
    )

    brain = runtime.orchestrator.agent_brain
    assert isinstance(brain, AgentBrain)
    assert isinstance(brain.llm_service, LLMService)
    provider = brain.llm_service.provider
    assert isinstance(provider, GLMProvider)
    assert provider.api_key == "test-key"
    assert provider.model == "glm-test-model"
    assert provider.timeout == 19
    assert provider.client is client
    assert runtime.orchestrator.llm is not None


def test_builder_keeps_legacy_path_for_empty_glm_key(tmp_path):
    runtime = build_runtime(
        settings=make_settings(
            tmp_path,
            glm_api_key="",
        ),
        http_client=RecordingHTTPClient(glm_response("unused")),
    )

    assert runtime.orchestrator.agent_brain is None

    decision = asyncio.run(
        runtime.orchestrator.reason(
            AgentState(
                user_id="user-1",
                conversation_id="conversation-1",
                user_message="Hello",
            )
        )
    )

    assert decision == FinalAnswer(response="mock response")


def test_enabled_agent_brain_does_not_call_legacy_llm(tmp_path):
    client = RecordingHTTPClient(glm_response("GLM reply"))
    runtime = build_runtime(
        settings=make_settings(
            tmp_path,
            glm_api_key="test-key",
        ),
        http_client=client,
    )

    class FailingLegacyLLM:
        async def generate(self, prompt: str) -> str:
            raise AssertionError("legacy LLM was called")

    runtime.orchestrator.llm = FailingLegacyLLM()

    reply = asyncio.run(
        runtime.agent_controller.run(
            user_id="user-1",
            conversation_id="conversation-1",
            message="Hello",
        )
    )

    assert reply == "GLM reply"
    assert len(client.calls) == 1


def test_enabled_glm_http_error_propagates_unchanged(tmp_path):
    error = RuntimeError("GLM unavailable")
    runtime = build_runtime(
        settings=make_settings(
            tmp_path,
            glm_api_key="test-key",
        ),
        http_client=RecordingHTTPClient(error),
    )

    with pytest.raises(RuntimeError) as exc_info:
        asyncio.run(
            runtime.agent_controller.run(
                user_id="user-1",
                conversation_id="conversation-1",
                message="Hello",
            )
        )

    assert exc_info.value is error
