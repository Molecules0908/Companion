from fastapi.testclient import TestClient

from app.api.routes.chat import get_chat_service
from app.core.avatar import AvatarState
from app.core.conversation import ChatResult
from app.main import app


class FakeChatService:
    def __init__(
        self,
        avatar_state: AvatarState | None = None,
    ) -> None:
        self.calls: list[tuple[str, str, str | None]] = []
        self.avatar_state = (
            avatar_state or AvatarState.default()
        )

    async def chat(
        self,
        user_id: str,
        message: str,
        conversation_id: str | None = None,
    ) -> ChatResult:
        self.calls.append((user_id, message, conversation_id))
        return ChatResult(
            reply="agent reply",
            conversation_id=(
                conversation_id or "generated-conversation"
            ),
            avatar_state=self.avatar_state,
        )


def test_chat_api_uses_chat_service_and_returns_reply():
    service = FakeChatService()
    app.dependency_overrides[get_chat_service] = (
        lambda: service
    )
    try:
        response = TestClient(app).post(
            "/chat",
            json={
                "user_id": "test-user",
                "message": "Hello",
            },
        )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    assert response.json() == {
        "reply": "agent reply",
        "conversation_id": "generated-conversation",
        "avatar_state": {
            "status": "idle",
            "expression": "neutral",
            "action": "none",
        },
    }
    assert service.calls == [("test-user", "Hello", None)]


def test_chat_api_forwards_explicit_conversation_id():
    service = FakeChatService()
    app.dependency_overrides[get_chat_service] = lambda: service
    try:
        response = TestClient(app).post(
            "/chat",
            json={
                "user_id": "test-user",
                "message": "Continue",
                "conversation_id": "conversation-1",
            },
        )
    finally:
        app.dependency_overrides.clear()

    assert response.json()["conversation_id"] == "conversation-1"
    assert service.calls == [
        ("test-user", "Continue", "conversation-1")
    ]


def test_chat_api_serializes_selected_avatar_state():
    service = FakeChatService(
        AvatarState(
            status="idle",
            expression="happy",
            action="wave",
        )
    )
    app.dependency_overrides[get_chat_service] = lambda: service
    try:
        response = TestClient(app).post(
            "/chat",
            json={
                "user_id": "test-user",
                "message": "I am happy",
            },
        )
    finally:
        app.dependency_overrides.clear()

    assert response.json()["avatar_state"] == {
        "status": "idle",
        "expression": "happy",
        "action": "wave",
    }
