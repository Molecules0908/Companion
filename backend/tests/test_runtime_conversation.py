from app.core.runtime.builder import (
    build_chat_service,
    build_runtime,
)
from app.core.container import (
    get_chat_service,
    get_runtime,
)
from app.modules.conversation.chat import ChatService
from app.modules.conversation.sqlite_store import (
    SQLiteConversationStore,
)
from app.modules.memory.rule_extractor import (
    RuleBasedMemoryExtractor,
)
from app.modules.emotion.rule_detector import (
    RuleBasedEmotionDetector,
)


def test_builder_builds_chat_service_with_existing_controller(
    tmp_path,
):
    runtime = build_runtime()
    path = tmp_path / "conversation.db"
    companion_path = tmp_path / "companion.db"

    chat_service = build_chat_service(
        runtime.agent_controller,
        path,
        companion_path,
        memory_service=runtime.orchestrator.memory.service,
        conversation_service=(
            runtime.orchestrator.conversation.service
        ),
    )

    assert isinstance(chat_service, ChatService)
    assert (
        chat_service.agent_controller
        is runtime.agent_controller
    )
    assert (
        chat_service.memory_service
        is runtime.orchestrator.memory.service
    )
    assert isinstance(
        chat_service.memory_extractor,
        RuleBasedMemoryExtractor,
    )
    assert isinstance(
        chat_service.emotion_detector,
        RuleBasedEmotionDetector,
    )
    conversation_service = (
        chat_service.conversation_service
    )
    assert (
        conversation_service
        is runtime.orchestrator.conversation.service
    )
    assert isinstance(
        conversation_service.store,
        SQLiteConversationStore,
    )
    assert conversation_service.store.database_path == (
        runtime.orchestrator.conversation.service.store.database_path
    )
    profile = chat_service.companion_service.get_companion(
        chat_service.companion_id
    )
    assert profile.name == "Companion"
    assert profile.personality == "patient, friendly"
    assert profile.speaking_style == "warm"


def test_builder_reuses_default_companion_across_instances(
    tmp_path,
):
    runtime = build_runtime()
    conversation_path = tmp_path / "conversation.db"
    companion_path = tmp_path / "companion.db"
    first = build_chat_service(
        runtime.agent_controller,
        conversation_path,
        companion_path,
    )
    original_id = first.companion_id
    first.companion_service.update_profile(
        original_id,
        "Nova",
        "curious",
        "concise",
    )

    second = build_chat_service(
        runtime.agent_controller,
        conversation_path,
        companion_path,
    )
    restored = second.companion_service.get_companion(
        second.companion_id
    )

    assert second.companion_id == original_id
    assert restored.name == "Nova"
    assert restored.personality == "curious"
    assert restored.speaking_style == "concise"


def test_container_chat_service_reuses_shared_controller():
    get_chat_service.cache_clear()
    get_runtime.cache_clear()
    try:
        runtime = get_runtime()
        chat_service = get_chat_service()

        assert (
            chat_service.agent_controller
            is runtime.agent_controller
        )
        assert (
            chat_service.memory_service
            is runtime.orchestrator.memory.service
        )
        assert (
            chat_service.conversation_service
            is runtime.orchestrator.conversation.service
        )
        assert get_chat_service() is chat_service
        assert get_runtime() is runtime
    finally:
        get_chat_service.cache_clear()
        get_runtime.cache_clear()
