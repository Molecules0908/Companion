from app.core.config.settings import Settings
from app.core.runtime.builder import build_chat_service, build_runtime
from app.modules.relationship.models import RelationshipState
from app.modules.relationship.provider import RelationshipProvider
from app.modules.relationship.service import RelationshipService
from app.modules.relationship.sqlite_repository import (
    SQLiteRelationshipRepository,
)


def make_settings(tmp_path) -> Settings:
    return Settings(
        memory_database_path=str(tmp_path / "memory.db"),
        conversation_database_path=str(tmp_path / "conversation.db"),
        companion_database_path=str(tmp_path / "companion.db"),
        relationship_database_path=str(tmp_path / "relationship.db"),
        task_database_path=str(tmp_path / "task.db"),
        vision_database_path=str(tmp_path / "vision.db"),
    )


def test_runtime_uses_persistent_relationship_provider(tmp_path) -> None:
    settings = make_settings(tmp_path)
    first = build_runtime(settings)
    provider = first.orchestrator.relationship

    assert isinstance(provider, RelationshipProvider)
    SQLiteRelationshipRepository(settings.relationship_database_path).save(
        RelationshipState(user_id="user-a", interaction_count=4)
    )

    second = build_runtime(settings)
    restored = second.orchestrator.relationship.get_relationship("user-a")
    assert restored is not None
    assert restored.interaction_count == 4


def test_chat_service_uses_relationship_service_when_path_is_configured(
    tmp_path,
) -> None:
    settings = make_settings(tmp_path)
    runtime = build_runtime(settings)
    service = build_chat_service(
        runtime.agent_controller,
        settings.conversation_database_path,
        settings.companion_database_path,
        relationship_database_path=settings.relationship_database_path,
    )

    assert isinstance(service.relationship_service, RelationshipService)
