from app.core.config.settings import Settings
from app.core.runtime.builder import build_chat_service, build_runtime
from app.modules.avatar.provider import AvatarProvider
from app.modules.avatar.service import AvatarService


def settings(tmp_path):
    return Settings(
        memory_database_path=str(tmp_path / "memory.db"),
        conversation_database_path=str(tmp_path / "conversation.db"),
        companion_database_path=str(tmp_path / "companion.db"),
        relationship_database_path=str(tmp_path / "relationship.db"),
        emotion_database_path=str(tmp_path / "emotion.db"),
        avatar_database_path=str(tmp_path / "avatar.db"),
        avatar_id="avatar-a",
        task_database_path=str(tmp_path / "task.db"),
        vision_database_path=str(tmp_path / "vision.db"),
    )


def test_runtime_builds_read_only_avatar_provider(tmp_path):
    runtime = build_runtime(settings(tmp_path))

    assert isinstance(runtime.orchestrator.avatar, AvatarProvider)
    assert runtime.orchestrator.avatar_id == "avatar-a"
    assert runtime.orchestrator.avatar.get_profile("avatar-a") is not None


def test_chat_service_builds_avatar_commit_service(tmp_path):
    config = settings(tmp_path)
    runtime = build_runtime(config)
    service = build_chat_service(
        runtime.agent_controller,
        config.conversation_database_path,
        config.companion_database_path,
        avatar_database_path=config.avatar_database_path,
        avatar_id=config.avatar_id,
    )

    assert isinstance(service.avatar_service, AvatarService)
    assert service.avatar_id == "avatar-a"


def test_avatar_database_initialization_failure_is_fail_open(
    tmp_path, monkeypatch
):
    import app.core.runtime.builder as builder

    class BrokenRepository:
        def __init__(self, path):
            raise OSError("avatar database unavailable")

    monkeypatch.setattr(builder, "SQLiteAvatarRepository", BrokenRepository)
    runtime = build_runtime(settings(tmp_path))

    assert runtime.orchestrator.avatar is None
    assert runtime.orchestrator.expression_policy is None

