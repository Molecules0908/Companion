from pathlib import Path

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
from app.modules.planning.bridge import PlanTaskBridge

from app.modules.personality.service import PersonalityService
from app.modules.personality.provider import PersonalityProvider

from app.modules.emotion.state import EmotionState
from app.modules.emotion.service import EmotionService
from app.modules.emotion.provider import EmotionProvider
from app.modules.emotion.rule_detector import (
    RuleBasedEmotionDetector,
)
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


def _get_or_create_default_companion(
    companion_store: SQLiteCompanionStore,
    companion_service: CompanionService,
):
    profile = companion_store.get_default()
    if profile is not None:
        return profile
    return companion_service.create_companion(
        "Companion",
        "patient, friendly",
        "warm",
        description="温暖可靠的AI伙伴",
        tone="warm",
        traits=("friendly", "patient", "supportive"),
        communication_style="像长期陪伴用户的伙伴一样交流。",
    )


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
    profile = _get_or_create_default_companion(
        companion_store,
        companion_service,
    )
    personality_service = PersonalityService(
        companion_service,
        profile.companion_id,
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
        personality_service=personality_service,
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
    companion_profile = _get_or_create_default_companion(
        companion_store,
        companion_service,
    )
    personality_service = PersonalityService(
        companion_service,
        companion_profile.companion_id,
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
        emotion=emotion,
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
