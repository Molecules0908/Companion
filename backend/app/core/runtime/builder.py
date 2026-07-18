from app.core.config.settings import get_settings
from app.core.factory.llm_factory import LLMFactory
from app.core.orchestrator.orchestrator import ConversationOrchestrator
from app.core.runtime.runtime import CompanionRuntime

from app.infrastructure.http.client import HTTPClient

from app.modules.memory.store import MemoryStore
from app.modules.memory.service import MemoryService
from app.modules.memory.provider import InMemoryMemoryProvider


class DummyOutput:
    """
    Temporary output adapter.

    Real output layer will be added later.
    """

    async def send(
        self,
        message: str,
    ) -> None:
        pass


def build_runtime() -> CompanionRuntime:
    """
    Build complete Companion runtime.
    """

    # Load configuration
    settings = get_settings()

    # Infrastructure
    http_client = HTTPClient()

    # LLM
    llm = LLMFactory.create(
        settings,
        http_client,
    )

    # Memory
    store = MemoryStore()

    service = MemoryService(
        store
    )

    memory = InMemoryMemoryProvider(
        service
    )

    # Output
    output = DummyOutput()

    # Conversation core
    orchestrator = ConversationOrchestrator(
        memory=memory,
        llm=llm,
        output=output,
    )

    # Runtime
    return CompanionRuntime(
        orchestrator
    )