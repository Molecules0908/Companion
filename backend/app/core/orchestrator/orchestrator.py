from collections.abc import Callable
import logging

from app.core.action.models import ActionDecision
from app.core.action.resolver import ActionResolver
from app.core.avatar import AvatarController
from app.core.avatar.execution_context import (
    update_avatar_execution_state,
)
from app.core.context.conversation_context import ConversationContext
from app.core.agent.context import AgentContext
from app.core.agent.context_formatter import build_prompt_context
from app.core.agent.models import AgentDecision
from app.core.agent.state import AgentState
from app.core.contracts.memory import MemoryProvider
from app.core.contracts.conversation import ConversationProvider
from app.core.contracts.llm import LLMProvider
from app.core.contracts.output import OutputAdapter
from app.core.execution.engine import ExecutionEngine
from app.core.execution.task_loop import TaskExecutionLoop
from app.core.knowledge import KnowledgeRetriever
from app.core.companion.execution_context import (
    get_companion_execution_context,
)
from app.core.orchestrator.decision_parser import (
    parse_agent_decision,
)
from app.core.planning.models import PlanningDecision
from app.core.planning.planner import Planner
from app.core.tools.definition import ToolDefinition

from app.modules.personality.provider import PersonalityProvider
from app.modules.emotion.provider import EmotionProvider
from app.modules.agent.brain import AgentBrain
from app.modules.planning.bridge import PlanTaskBridge
from app.modules.task.service import TaskService
from app.modules.task.progress import TaskProgressService
from app.core.task.progress import TaskProgress
from app.core.task.step import TaskStep
from app.memory.intelligence import MemoryIntelligenceService


logger = logging.getLogger(__name__)


class ConversationOrchestrator:
    """
    Central coordinator of conversation processing.

    The orchestrator coordinates capabilities,
    but does not implement them.
    """

    def __init__(
        self,
        memory: MemoryProvider,
        llm: LLMProvider,
        output: OutputAdapter,
        personality: PersonalityProvider | None = None,
        emotion: EmotionProvider | None = None,
        tool_definitions: (
            Callable[[], list[ToolDefinition]] | None
        ) = None,
        task_service: TaskService | None = None,
        planner: Planner | None = None,
        plan_task_bridge: PlanTaskBridge | None = None,
        execution_engine: ExecutionEngine | None = None,
        action_resolver: ActionResolver | None = None,
        task_execution_loop: TaskExecutionLoop | None = None,
        task_progress_service: TaskProgressService | None = None,
        agent_brain: AgentBrain | None = None,
        conversation: ConversationProvider | None = None,
        knowledge_retriever: KnowledgeRetriever | None = None,
        avatar_controller: AvatarController | None = None,
        memory_intelligence: MemoryIntelligenceService | None = None,
    ):
        self.memory = memory
        self.llm = llm
        self.output = output
        self.personality = personality
        self.emotion = emotion
        self.tool_definitions = tool_definitions
        self.task_service = task_service
        self.planner = planner
        self.plan_task_bridge = plan_task_bridge
        self.execution_engine = execution_engine
        self.action_resolver = action_resolver
        self.task_execution_loop = task_execution_loop
        self.task_progress_service = task_progress_service
        self.agent_brain = agent_brain
        self.conversation = conversation
        self.knowledge_retriever = knowledge_retriever
        self.avatar_controller = avatar_controller
        self.memory_intelligence = memory_intelligence

    def plan(self, goal: str) -> PlanningDecision:
        """Produce a plan through the configured Planner."""

        if self.planner is None:
            raise RuntimeError("Planner is not configured")
        return self.planner.plan(goal)

    def create_plan_steps(
        self,
        task_id: str,
        goal: str,
    ) -> list[TaskStep]:
        """Plan a goal and persist its explicit task steps."""

        decision = self.plan(goal)
        if self.plan_task_bridge is None:
            raise RuntimeError(
                "PlanTaskBridge is not configured"
            )
        return self.plan_task_bridge.create_steps_from_plan(
            task_id,
            decision,
        )

    def resolve_action(
        self,
        step: TaskStep,
    ) -> ActionDecision:
        """Resolve an explicit action for a task step."""

        if self.action_resolver is None:
            raise RuntimeError(
                "ActionResolver is not configured"
            )
        return self.action_resolver.resolve(step)

    def get_task_progress(
        self,
        task_id: str,
    ) -> TaskProgress:
        """Return the current derived progress for a Task."""

        if self.task_progress_service is None:
            raise RuntimeError(
                "TaskProgressService is not configured"
            )
        return self.task_progress_service.get_progress(task_id)

    async def handle(
        self,
        context: ConversationContext,
    ) -> str:
        """
        Process one conversation turn.
        """

        self._process_memory_intelligence(context.user_id, context.message)

        memories = await self.memory.retrieve(
            user_id=context.user_id,
            query=context.message,
        )

        context.memories = memories

        companion_context = get_companion_execution_context()
        if companion_context is not None:
            context.personality = companion_context.profile
        elif self.personality:
            context.personality = (
                self.personality.get_profile()
            )

        if self.emotion:
            context.emotion = (
                self.emotion.get_state()
            )

        prompt = self._build_prompt(
            context
        )

        response = await self.llm.generate(
            prompt
        )

        await self.output.send(
            response
        )

        return response

    async def reason(
        self,
        state: AgentState,
    ) -> AgentDecision:
        """Produce the next decision for an agent run."""

        self._process_memory_intelligence(state.user_id, state.user_message)
        memories = await self.memory.retrieve_all(
            user_id=state.user_id,
        )
        definitions = (
            self.tool_definitions()
            if self.tool_definitions is not None
            else []
        )
        companion_context = (
            get_companion_execution_context()
        )
        personality = (
            companion_context.profile
            if companion_context is not None
            else (
                self.personality.get_profile()
                if self.personality
                else None
            )
        )
        personality_context = (
            self.personality.build_context(personality)
            if (
                self.personality is not None
                and hasattr(self.personality, "build_context")
            )
            else ""
        )
        emotion = (
            self.emotion.get_state()
            if self.emotion
            else None
        )
        tasks = (
            self.task_service.list_tasks(state.user_id)
            if self.task_service
            else []
        )
        conversation_history = (
            self.conversation.get_recent_messages(
                state.conversation_id,
                state.user_id,
                limit=10,
                exclude_message_id=state.current_message_id,
            )
            if self.conversation
            else []
        )
        knowledge_context = (
            self.knowledge_retriever.retrieve(
                state.user_message,
                limit=5,
            )
            if self.knowledge_retriever is not None
            else []
        )
        context = AgentContext(
            user_id=state.user_id,
            conversation_id=state.conversation_id,
            message=state.user_message,
            memories=memories,
            personality=personality,
            personality_context=personality_context,
            emotion=emotion,
            tools=definitions,
            observations=list(state.tool_results),
            tasks=tasks,
            conversation_history=conversation_history,
            emotion_state=state.emotion_state,
            knowledge_context=knowledge_context,
        )
        if self.agent_brain is not None:
            decision = await self.agent_brain.reason(context)
        else:
            prompt = build_prompt_context(context)
            output = await self.llm.generate(prompt)
            decision = parse_agent_decision(output)

        if self.avatar_controller is not None:
            update_avatar_execution_state(
                self.avatar_controller.decide(context)
            )

        return decision

    def _process_memory_intelligence(self, user_id: str, message: str) -> None:
        if self.memory_intelligence is None:
            return
        try:
            self.memory_intelligence.process(user_id, message)
        except Exception:
            logger.exception(
                "Memory intelligence failed for user %s",
                user_id,
            )

    def _build_prompt(
        self,
        context: ConversationContext,
    ) -> str:
        """
        Build temporary model prompt.
        """

        memory_text = "\n".join(
            context.memories
        )

        personality_text = ""

        if context.personality:
            personality_text = (
                self.personality.build_context(
                    context.personality
                )
                if (
                    self.personality is not None
                    and hasattr(
                        self.personality,
                        "build_context",
                    )
                )
                else (
                    f"Name: {context.personality.name}\n"
                    f"Style: {context.personality.style}\n"
                    f"Traits: "
                    f"{', '.join(context.personality.traits)}"
                )
            )

        emotion_text = ""

        if context.emotion:
            emotion_text = (
                f"Current emotion: "
                f"{context.emotion.current}\n"
                f"Intensity: "
                f"{context.emotion.intensity}"
            )

        return (
            f"Personality:\n"
            f"{personality_text}\n\n"
            f"Emotion:\n"
            f"{emotion_text}\n\n"
            f"User message:\n"
            f"{context.message}\n\n"
            f"Relevant memory:\n"
            f"{memory_text}"
        )
