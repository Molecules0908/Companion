from app.core.config.settings import Settings
from app.core.runtime.builder import build_chat_service, build_runtime
from app.modules.emotion.provider import EmotionProvider
from app.modules.emotion.service import EmotionService
from app.modules.emotion.sqlite_repository import SQLiteEmotionRepository
from app.modules.emotion.state import EmotionState


def make_settings(tmp_path) -> Settings:
    return Settings(
        memory_database_path=str(tmp_path / "memory.db"),
        conversation_database_path=str(tmp_path / "conversation.db"),
        companion_database_path=str(tmp_path / "companion.db"),
        relationship_database_path=str(tmp_path / "relationship.db"),
        emotion_database_path=str(tmp_path / "emotion.db"),
        task_database_path=str(tmp_path / "task.db"),
        vision_database_path=str(tmp_path / "vision.db"),
    )


def test_runtime_uses_persistent_per_user_emotion_provider(tmp_path) -> None:
    settings = make_settings(tmp_path)
    first = build_runtime(settings)
    assert isinstance(first.orchestrator.emotion, EmotionProvider)

    SQLiteEmotionRepository(settings.emotion_database_path).save(
        EmotionState(user_id="user-a", dominant_emotion="calm")
    )

    second = build_runtime(settings)
    restored = second.orchestrator.emotion.get_emotion("user-a")
    assert restored is not None
    assert restored.dominant_emotion == "calm"


def test_chat_service_uses_emotion_service_when_path_configured(tmp_path) -> None:
    settings = make_settings(tmp_path)
    runtime = build_runtime(settings)
    service = build_chat_service(
        runtime.agent_controller,
        settings.conversation_database_path,
        settings.companion_database_path,
        emotion_database_path=settings.emotion_database_path,
    )

    assert isinstance(service.companion_emotion_service, EmotionService)


def test_runtime_emotion_repository_initialization_is_fail_open(
    tmp_path, monkeypatch
) -> None:
    import app.core.runtime.builder as builder

    class BrokenRepository:
        def __init__(self, path):
            raise OSError("emotion database unavailable")

    monkeypatch.setattr(builder, "SQLiteEmotionRepository", BrokenRepository)

    runtime = build_runtime(make_settings(tmp_path))

    assert runtime.orchestrator.emotion is None
    assert runtime.orchestrator.emotion_policy is None


def test_chat_service_emotion_repository_initialization_is_fail_open(
    tmp_path, monkeypatch
) -> None:
    import app.core.runtime.builder as builder

    settings = make_settings(tmp_path)
    runtime = build_runtime(settings)

    class BrokenRepository:
        def __init__(self, path):
            raise OSError("emotion database unavailable")

    monkeypatch.setattr(builder, "SQLiteEmotionRepository", BrokenRepository)
    service = build_chat_service(
        runtime.agent_controller,
        settings.conversation_database_path,
        settings.companion_database_path,
        emotion_database_path=settings.emotion_database_path,
    )

    assert service.companion_emotion_service is None
