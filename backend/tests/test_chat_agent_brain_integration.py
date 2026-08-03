from uuid import UUID

from fastapi.testclient import TestClient

from app.api.routes.chat import get_chat_service
from app.core.config.settings import Settings
from app.core.runtime.builder import build_chat_service, build_runtime
from app.main import app
from app.modules.relationship.sqlite_repository import (
    SQLiteRelationshipRepository,
)
from app.modules.emotion.sqlite_repository import SQLiteEmotionRepository


class RecordingGLMHTTPClient:
    def __init__(self):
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
        return {
            "choices": [
                {
                    "message": {
                        "content": "GLM full-chain reply",
                    }
                }
            ]
        }


def test_chat_api_reaches_glm_with_memory_and_prior_conversation(
    tmp_path,
):
    conversation_path = tmp_path / "conversation.db"
    companion_path = tmp_path / "companion.db"
    relationship_path = tmp_path / "relationship.db"
    emotion_path = tmp_path / "emotion.db"
    settings = Settings(
        llm_provider="mock",
        glm_api_key="fake-glm-key",
        glm_model="glm-test-model",
        timeout=23,
        task_database_path=str(tmp_path / "task.db"),
        memory_database_path=str(tmp_path / "memory.db"),
        conversation_database_path=str(conversation_path),
        companion_database_path=str(companion_path),
        relationship_database_path=str(relationship_path),
        emotion_database_path=str(emotion_path),
        vision_database_path=str(tmp_path / "vision.db"),
    )
    http_client = RecordingGLMHTTPClient()
    runtime = build_runtime(
        settings=settings,
        http_client=http_client,
    )
    chat_service = build_chat_service(
        runtime.agent_controller,
        conversation_path,
        companion_path,
        memory_service=runtime.orchestrator.memory.service,
        conversation_service=(
            runtime.orchestrator.conversation.service
        ),
        relationship_database_path=relationship_path,
        emotion_database_path=emotion_path,
    )
    app.dependency_overrides[get_chat_service] = (
        lambda: chat_service
    )
    try:
        client = TestClient(app)
        first_response = client.post(
            "/chat",
            json={
                "user_id": "demo-user",
                "message": "我叫黄郝辉",
            },
        )
        conversation_id = first_response.json()[
            "conversation_id"
        ]
        response = client.post(
            "/chat",
            json={
                "user_id": "demo-user",
                "message": "你还记得我的名字吗？我有点累",
                "conversation_id": conversation_id,
            },
        )
    finally:
        app.dependency_overrides.clear()

    assert first_response.status_code == 200
    assert response.status_code == 200
    response_payload = response.json()
    assert {
        key: response_payload[key]
        for key in ("reply", "conversation_id", "avatar_state")
    } == {
        "reply": "GLM full-chain reply",
        "conversation_id": conversation_id,
        "avatar_state": {
            "status": "idle",
            "expression": "concerned",
            "action": "nod",
        },
    }
    assert response_payload["voice_context"]["profile"]["voice_id"] == "default"
    assert UUID(conversation_id).version == 4
    assert len(http_client.calls) == 2
    call = http_client.calls[1]
    assert call["url"] == (
        "https://open.bigmodel.cn/api/paas/v4/"
        "chat/completions"
    )
    assert call["headers"]["Authorization"] == (
        "Bearer fake-glm-key"
    )
    assert call["json"]["model"] == "glm-test-model"
    prompt = call["json"]["messages"][0]["content"]
    assert "Name: Companion" in prompt
    assert "Personality: patient, friendly" in prompt
    assert "Speaking Style: warm" in prompt
    assert "Relationship:\nFamiliarity: 0.01" in prompt
    assert "Interaction Count: 1" in prompt
    assert "User Memory:\n- name: 黄郝辉" in prompt
    assert "Dominant Emotion: concerned" in prompt
    assert (
        "Current User Emotion:\n"
        "Emotion: tired\n"
        "Intensity: 1.0"
    ) in prompt
    assert "Recent Conversation:" in prompt
    assert "User:\n我叫黄郝辉" in prompt
    assert "Assistant:\nGLM full-chain reply" in prompt
    assert (
        "Current User:\n你还记得我的名字吗？我有点累"
    ) in prompt
    recent = prompt.split(
        "Recent Conversation:",
        maxsplit=1,
    )[1].split("Current Tasks:", maxsplit=1)[0]
    assert "你还记得我的名字吗？我有点累" not in recent
    assert f"Conversation ID: {conversation_id}" in prompt

    persisted_emotion = SQLiteEmotionRepository(emotion_path).get("demo-user")
    assert persisted_emotion is not None
    assert persisted_emotion.dominant_emotion == "concerned"

    memories = (
        runtime.orchestrator.memory.service.list_memories(
            "demo-user"
        )
    )
    assert [
        (memory.key, memory.value, memory.category)
        for memory in memories
    ] == [("name", "黄郝辉", "profile")]
    history = (
        chat_service.conversation_service
        .list_conversation_history(
            conversation_id,
            "demo-user",
            10,
        )
    )
    assert [
        (message.role, message.content)
        for message in history
    ] == [
        ("user", "我叫黄郝辉"),
        ("assistant", "GLM full-chain reply"),
        ("user", "你还记得我的名字吗？我有点累"),
        ("assistant", "GLM full-chain reply"),
    ]
    relationship = SQLiteRelationshipRepository(
        relationship_path
    ).get("demo-user")
    assert relationship is not None
    assert relationship.interaction_count == 2
    assert relationship.familiarity == 0.02
