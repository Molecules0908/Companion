from pathlib import Path
import logging

from app.core.config.settings import Settings, get_settings
from app.core.action.simple import SimpleActionResolver
from app.core.agent.controller import AgentController
from app.core.agent.loop import AgentLoop
from app.core.events import InMemoryEventBus
from app.core.execution.engine import ExecutionEngine
from app.core.execution.task_loop import TaskExecutionLoop
from app.core.factory.llm_factory import LLMFactory
from app.core.orchestrator.orchestrator import ConversationOrchestrator
from app.core.planning.simple import SimplePlanner
from app.core.runtime.runtime import CompanionRuntime
from app.core.contracts.tool import ToolProvider
from app.core.tools.executor import ToolExecutor
from app.core.tools.provider import ExecutorToolProvider
from app.core.tools.registry import ToolRegistry

from app.infrastructure.http.client import HTTPClient

from app.memory.provider import AgentMemoryProvider
from app.memory.intelligence import MemoryIntelligenceService
from app.memory.service import MemoryService
from app.memory.sqlite_repository import SQLiteMemoryRepository
from app.modules.agent import AgentBrain
from app.modules.avatar import RuleBasedAvatarController
from app.modules.avatar.expression_policy import RuleBasedExpressionPolicy
from app.modules.avatar.profile import AvatarProfile
from app.modules.avatar.provider import AvatarProvider
from app.modules.avatar.service import AvatarService
from app.modules.avatar.sqlite_repository import SQLiteAvatarRepository
from app.modules.llm import GLMProvider, LLMService
from app.modules.memory.rule_extractor import (
    RuleBasedMemoryExtractor,
)
from app.modules.conversation.chat import ChatService
from app.modules.conversation.service import ConversationService
from app.modules.conversation.provider import (
    StoredConversationProvider,
)
from app.modules.conversation.sqlite_store import (
    SQLiteConversationStore,
)
from app.modules.companion.service import CompanionService
from app.modules.companion.sqlite_store import (
    SQLiteCompanionStore,
)
from app.modules.context import ContextAssembler
from app.modules.planning.bridge import PlanTaskBridge

from app.modules.personality.loader import PersonalityLoader
from app.modules.personality.provider import PersonalityProvider
from app.modules.relationship.provider import RelationshipProvider
from app.modules.relationship.service import RelationshipService
from app.modules.relationship.sqlite_repository import (
    SQLiteRelationshipRepository,
)

from app.modules.emotion.service import EmotionService
from app.modules.emotion.provider import EmotionProvider
from app.modules.emotion.policy import RuleBasedEmotionPolicy
from app.modules.emotion.sqlite_repository import SQLiteEmotionRepository
from app.modules.emotion.rule_detector import (
    RuleBasedEmotionDetector,
)
from app.modules.voice.profile_provider import VoiceProfileProvider
from app.modules.voice.sqlite_repository import SQLiteVoiceRepository
from app.modules.voice.style_policy import VoiceStylePolicy
from app.plugins.tools.calculator import CalculatorTool
from app.plugins.tools.task import (
    CreateTaskTool,
    CreateTaskStepTool,
    ListTasksTool,
    ListTaskStepsTool,
    UpdateTaskStatusTool,
)
from app.modules.task.service import TaskService
from app.modules.task.progress import TaskProgressService
from app.modules.task.sqlite_store import SQLiteTaskStore


logger = logging.getLogger(__name__)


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


def build_chat_service(
    agent_controller: AgentController,
    conversation_database_path: str | Path,
    companion_database_path: str | Path,
    *,
    memory_service: MemoryService | None = None,
    conversation_service: ConversationService | None = None,
    relationship_database_path: str | Path | None = None,
    emotion_database_path: str | Path | None = None,
    avatar_database_path: str | Path | None = None,
    avatar_id: str = "default",
) -> ChatService:
    """Build ChatService around an existing AgentController."""

    if conversation_service is None:
        conversation_store = SQLiteConversationStore(
            conversation_database_path
        )
        conversation_service = ConversationService(
            conversation_store
        )
    companion_store = SQLiteCompanionStore(
        companion_database_path
    )
    companion_service = CompanionService(companion_store)
    relationship_service = (
        RelationshipService(
            SQLiteRelationshipRepository(relationship_database_path)
        )
        if relationship_database_path is not None
        else None
    )
    companion_emotion_service = None
    if emotion_database_path is not None:
        try:
            companion_emotion_service = EmotionService(
                SQLiteEmotionRepository(emotion_database_path)
            )
        except Exception:
            logger.exception("Companion emotion persistence is unavailable")
    avatar_service = None
    if avatar_database_path is not None:
        try:
            avatar_service = AvatarService(
                SQLiteAvatarRepository(avatar_database_path)
            )
        except Exception:
            logger.exception("Avatar persistence is unavailable")
    profile = companion_store.get_default()
    if profile is None:
        legacy = PersonalityLoader(
            "app/core/config/personality.json"
        ).load()
        profile = companion_service.create_companion(
            legacy.name,
            ", ".join(legacy.traits),
            legacy.style,
        )
    return ChatService(
        conversation_service,
        agent_controller,
        companion_service,
        profile.companion_id,
        memory_extractor=(
            RuleBasedMemoryExtractor()
            if memory_service is not None
            else None
        ),
        memory_service=memory_service,
        emotion_detector=RuleBasedEmotionDetector(),
        relationship_service=relationship_service,
        companion_emotion_service=companion_emotion_service,
        avatar_id=avatar_id,
        avatar_service=avatar_service,
    )


def build_runtime(
    settings: Settings | None = None,
    http_client: HTTPClient | None = None,
) -> CompanionRuntime:
    """
    Build complete Companion runtime.
    """

    # Load configuration
    settings = settings or get_settings()

    # Infrastructure
    http_client = http_client or HTTPClient()

    # Events
    event_bus = InMemoryEventBus()

    # LLM
    llm = LLMFactory.create(
        settings,
        http_client,
    )
    agent_brain = None
    if settings.glm_api_key != "":
        glm_provider = GLMProvider(
            api_key=settings.glm_api_key,
            model=settings.glm_model,
            client=http_client,
            timeout=settings.timeout,
        )
        llm_service = LLMService(glm_provider)
        agent_brain = AgentBrain(llm_service)

    # Memory
    memory_store = SQLiteMemoryRepository(
        settings.memory_database_path
    )

    memory_service = MemoryService(
        memory_store
    )

    memory = AgentMemoryProvider(
        memory_service
    )
    memory_intelligence = MemoryIntelligenceService(memory_service)

    # Conversation history
    conversation_store = SQLiteConversationStore(
        settings.conversation_database_path
    )
    conversation_service = ConversationService(
        conversation_store
    )
    conversation = StoredConversationProvider(
        conversation_service
    )

    # Personality
    companion_store = SQLiteCompanionStore(
        settings.companion_database_path
    )
    companion_service = CompanionService(companion_store)
    if companion_service.get_default_profile() is None:
        legacy = PersonalityLoader(
            "app/core/config/personality.json"
        ).load()
        companion_service.create_companion(
            legacy.name,
            ", ".join(legacy.traits),
            legacy.style,
        )
    personality = PersonalityProvider(companion_service)

    # Relationship
    relationship_store = SQLiteRelationshipRepository(
        settings.relationship_database_path
    )
    relationship = RelationshipProvider(relationship_store)

    # Emotion
    emotion = None
    emotion_policy = None
    try:
        emotion_store = SQLiteEmotionRepository(
            settings.emotion_database_path
        )
        emotion = EmotionProvider(emotion_store)
        emotion_policy = RuleBasedEmotionPolicy()
    except Exception:
        logger.exception("Companion emotion persistence is unavailable")

    # Avatar
    avatar = None
    expression_policy = None
    try:
        avatar_store = SQLiteAvatarRepository(settings.avatar_database_path)
        if avatar_store.get_profile(settings.avatar_id) is None:
            avatar_store.save_profile(
                AvatarProfile(
                    avatar_id=settings.avatar_id,
                    name="Companion",
                    avatar_type="sprite-2d",
                    asset_reference="desktop-default",
                    expression_set=(
                        "idle", "happy", "concerned", "thinking"
                    ),
                    animation_set=(
                        "idle", "talking", "listening", "thinking",
                        "celebrating",
                    ),
                )
            )
        avatar = AvatarProvider(avatar_store)
        expression_policy = RuleBasedExpressionPolicy()
    except Exception:
        logger.exception("Avatar persistence is unavailable")

    # Voice
    voice = None
    voice_style_policy = None
    try:
        voice_store = SQLiteVoiceRepository(settings.voice_database_path)
        voice = VoiceProfileProvider(voice_store)
        voice_style_policy = VoiceStylePolicy()
    except Exception:
        logger.exception("Voice profile persistence is unavailable")

    # Output
    output = DummyOutput()

    # Agent context assembly
    context_assembler = ContextAssembler(
        memory=memory,
        personality=personality,
        relationship=relationship,
        emotion=emotion,
        emotion_policy=emotion_policy,
        conversation=conversation,
    )

    # Tasks
    task_store = SQLiteTaskStore(
        settings.task_database_path
    )
    task_service = TaskService(task_store)
    plan_task_bridge = PlanTaskBridge(task_service)

    # Tools
    tool_registry = ToolRegistry()
    tool_registry.register(CalculatorTool())
    tool_registry.register(
        CreateTaskTool(task_service)
    )
    tool_registry.register(
        ListTasksTool(task_service)
    )
    tool_registry.register(
        UpdateTaskStatusTool(task_service)
    )
    tool_registry.register(
        CreateTaskStepTool(task_service)
    )
    tool_registry.register(
        ListTaskStepsTool(task_service)
    )
    tool_executor = ToolExecutor(tool_registry)
    tool_provider = ExecutorToolProvider(tool_executor)

    # Execution
    execution_engine = ExecutionEngine(
        task_service,
        tool_provider,
    )

    # Planning
    planner = SimplePlanner()

    # Action
    action_resolver = SimpleActionResolver()

    # Task execution coordination
    task_execution_loop = TaskExecutionLoop(
        task_service,
        action_resolver,
        execution_engine,
    )
    task_progress_service = TaskProgressService(task_service)
    avatar_controller = RuleBasedAvatarController()

    # Conversation core
    orchestrator = ConversationOrchestrator(
        memory=memory,
        personality=personality,
        relationship=relationship,
        emotion=emotion,
        emotion_policy=emotion_policy,
        avatar=avatar,
        expression_policy=expression_policy,
        avatar_id=settings.avatar_id,
        voice=voice,
        voice_style_policy=voice_style_policy,
        voice_id=settings.voice_id,
        llm=llm,
        output=output,
        tool_definitions=tool_registry.list_definitions,
        task_service=task_service,
        planner=planner,
        plan_task_bridge=plan_task_bridge,
        execution_engine=execution_engine,
        action_resolver=action_resolver,
        task_execution_loop=task_execution_loop,
        task_progress_service=task_progress_service,
        agent_brain=agent_brain,
        conversation=conversation,
        avatar_controller=avatar_controller,
        memory_intelligence=memory_intelligence,
        context_assembler=context_assembler,
    )

    # Agent
    agent_loop = AgentLoop(
        orchestrator=orchestrator,
        tool_provider=tool_provider,
    )

    agent_controller = AgentController(
        agent_loop
    )

    # Runtime
    return CompanionRuntime(
        orchestrator=orchestrator,
        event_bus=event_bus,
        agent_controller=agent_controller,
    )
