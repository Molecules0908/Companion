from functools import lru_cache

from app.core.config.settings import get_settings
from app.core.runtime.builder import (
    build_chat_service,
    build_runtime,
)
from app.core.runtime.runtime import CompanionRuntime
from app.modules.conversation.chat import ChatService


@lru_cache
def get_runtime() -> CompanionRuntime:
    """Return the shared lazily constructed Runtime."""

    return build_runtime(settings=get_settings())


@lru_cache
def get_chat_service() -> ChatService:
    """Return ChatService sharing the Runtime AgentController."""

    runtime = get_runtime()
    if runtime.agent_controller is None:
        raise RuntimeError(
            "AgentController is not configured"
        )
    return build_chat_service(
        runtime.agent_controller,
        get_settings().conversation_database_path,
        get_settings().companion_database_path,
        memory_service=runtime.orchestrator.memory.service,
        conversation_service=(
            runtime.orchestrator.conversation.service
        ),
    )
