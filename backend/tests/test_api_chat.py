from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_chat_api() -> None:
    response = client.post(
        "/chat",
        json={
            "user_id": "test",
            "message": "你好",
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert "response" in data