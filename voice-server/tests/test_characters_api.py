from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_get_characters_returns_default_and_momo() -> None:
    response = client.get("/characters")

    assert response.status_code == 200
    assert response.json() == [
        {
            "id": "default",
            "name": "Companion",
            "description": "默认AI陪伴伙伴",
            "voice_id": "default",
        },
        {
            "id": "momo",
            "name": "Momo",
            "description": "可爱的AI陪伴伙伴",
            "voice_id": "test_voice",
        },
    ]


def test_get_character_returns_complete_configuration() -> None:
    response = client.get("/characters/momo")

    assert response.status_code == 200
    assert response.json()["persona"]["traits"] == [
        "活泼",
        "喜欢鼓励用户",
        "温暖",
    ]
    assert response.json()["speaking_style"] == {
        "tone": "friendly",
        "sentence_length": "short",
    }


def test_get_missing_character_returns_404() -> None:
    response = client.get("/characters/not_exist")

    assert response.status_code == 404


def test_get_character_prompt_returns_built_system_prompt() -> None:
    response = client.get("/characters/momo/prompt")

    assert response.status_code == 200
    assert response.json()["character_id"] == "momo"
    assert response.json()["system_prompt"].startswith(
        "你是 Momo，一个 AI 陪伴伙伴。\n\n你的特点："
    )


def test_get_missing_character_prompt_returns_404() -> None:
    response = client.get("/characters/not_exist/prompt")

    assert response.status_code == 404


def test_get_illegal_character_path_returns_404() -> None:
    response = client.get("/characters/%2E%2E%5Cdefault")

    assert response.status_code == 404
