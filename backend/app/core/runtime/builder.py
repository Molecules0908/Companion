from app.core.config.settings import get_settings
from app.core.events import (
    ConversationTurnCompleted,
    InMemoryEventBus,
)
from app.core.factory.llm_factory import LLMFactory
from app.core.orchestrator.orchestrator import ConversationOrchestrator
from app.core.runtime.runtime import CompanionRuntime

from app.infrastructure.http.client import HTTPClient

from app.modules.memory.handler import (
    ConversationTurnCompletedHandler,
)
from app.modules.memory.service import MemoryService
from app.modules.memory.provider import InMemoryMemoryProvider
from app.modules.memory.sqlite_store import SQLiteMemoryStore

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
    store = SQLiteMemoryStore(
        settings.memory_database_path
    )

    memory_service = MemoryService(
        store
    )

    memory = InMemoryMemoryProvider(
        memory_service
    )

    memory_handler = ConversationTurnCompletedHandler(
        memory_service
    )

    event_bus.subscribe(
        ConversationTurnCompleted,
        memory_handler,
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
