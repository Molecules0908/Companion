from app.core.config.settings import get_settings
from app.core.events import InMemoryEventBus
from app.core.factory.llm_factory import LLMFactory
from app.core.orchestrator.orchestrator import ConversationOrchestrator
from app.core.runtime.runtime import CompanionRuntime
from app.core.contracts.tool import ToolProvider
from app.core.tools.executor import ToolExecutor
from app.core.tools.provider import ExecutorToolProvider
from app.core.tools.registry import ToolRegistry

from app.infrastructure.http.client import HTTPClient

from app.modules.memory.store import MemoryStore
from app.modules.memory.service import MemoryService
from app.modules.memory.provider import InMemoryMemoryProvider

from app.modules.personality.loader import PersonalityLoader
from app.modules.personality.service import PersonalityService
from app.modules.personality.provider import PersonalityProvider

from app.modules.emotion.state import EmotionState
from app.modules.emotion.service import EmotionService
from app.modules.emotion.provider import EmotionProvider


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


def build_tool_provider() -> ToolProvider:
    """Build an independently usable tool provider."""

    registry = ToolRegistry()
    executor = ToolExecutor(registry)

    return ExecutorToolProvider(executor)


def build_runtime() -> CompanionRuntime:
    """
    Build complete Companion runtime.
    """

    # Load configuration
    settings = get_settings()

    # Infrastructure
    http_client = HTTPClient()

    # Events
    event_bus = InMemoryEventBus()

    # LLM
    llm = LLMFactory.create(
        settings,
        http_client,
    )

    # Memory
    store = MemoryStore()

    memory_service = MemoryService(
        store
    )

    memory = InMemoryMemoryProvider(
        memory_service
    )

    # Personality
    personality_loader = PersonalityLoader(
        "app/core/config/personality.json"
    )

    profile = personality_loader.load()

    personality_service = PersonalityService(
        profile
    )

    personality = PersonalityProvider(
        personality_service
    )

    # Emotion
    emotion_state = EmotionState(
        current="neutral",
        intensity=0.0,
    )

    emotion_service = EmotionService(
        emotion_state
    )

    emotion = EmotionProvider(
        emotion_service
    )

    # Output
    output = DummyOutput()

    # Conversation core
    orchestrator = ConversationOrchestrator(
        memory=memory,
        personality=personality,
        emotion=emotion,
        llm=llm,
        output=output,
    )

    # Runtime
    return CompanionRuntime(
        orchestrator=orchestrator,
        event_bus=event_bus,
    )
