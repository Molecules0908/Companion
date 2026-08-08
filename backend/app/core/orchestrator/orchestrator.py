from collections.abc import Callable
from datetime import datetime, timezone
import logging

from app.core.action.models import ActionDecision
from app.core.action.resolver import ActionResolver
from app.core.avatar import AvatarController, AvatarState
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
from app.modules.personality.adapter import LegacyPersonalityAdapter
from app.modules.personality.context import (
    PersonalityContext,
    PersonalityContextBuilder,
)
from app.modules.relationship.context import (
    RelationshipContext,
    RelationshipContextBuilder,
)
from app.modules.relationship.provider import RelationshipProvider
from app.core.companion import CompanionProfile
from app.core.agent.context_formatter import (
    _format_personality,
    _format_relationship,
)
from app.modules.emotion.provider import EmotionProvider
from app.modules.emotion.context import EmotionContext, EmotionContextBuilder
from app.modules.emotion.execution_context import (
    get_emotion_execution_context,
    set_candidate_emotion,
)
from app.modules.emotion.policy import EmotionPolicy
from app.modules.emotion.state import EmotionState
from app.modules.avatar.provider import AvatarProvider
from app.modules.avatar.expression_policy import ExpressionPolicy
from app.core.voice import VoiceContext
from app.core.voice.execution_context import (
    get_voice_execution_context,
    set_voice_context,
)
from app.modules.voice.profile_provider import VoiceProfileProvider
from app.modules.voice.style_policy import VoiceStylePolicy
from app.core.avatar.execution_context import (
    get_avatar_execution_context,
    set_avatar_candidate,
)
from app.modules.agent.brain import AgentBrain
from app.modules.planning.bridge import PlanTaskBridge
from app.modules.task.service import TaskService
from app.modules.task.progress import TaskProgressService
from app.core.task.progress import TaskProgress
from app.core.task.step import TaskStep
from app.memory.intelligence import MemoryIntelligenceService
from app.modules.context.assembler import ContextAssembler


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
        relationship: RelationshipProvider | None = None,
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
        personality_context_builder: PersonalityContextBuilder | None = None,
        relationship_context_builder: RelationshipContextBuilder | None = None,
        emotion_policy: EmotionPolicy | None = None,
        emotion_context_builder: EmotionContextBuilder | None = None,
        emotion_clock: Callable[[], datetime] | None = None,
        avatar: AvatarProvider | None = None,
        expression_policy: ExpressionPolicy | None = None,
        avatar_id: str = "default",
        avatar_clock: Callable[[], datetime] | None = None,
        voice: VoiceProfileProvider | None = None,
        voice_style_policy: VoiceStylePolicy | None = None,
        voice_id: str = "default",
        context_assembler: ContextAssembler | None = None,
    ):
        self.memory = memory
        self.llm = llm
        self.output = output
        self.personality = personality
        self.relationship = relationship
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
        self.personality_context_builder = (
            personality_context_builder or PersonalityContextBuilder()
        )
        self.relationship_context_builder = (
            relationship_context_builder or RelationshipContextBuilder()
        )
        self.emotion_policy = emotion_policy
        self.emotion_context_builder = (
            emotion_context_builder or EmotionContextBuilder()
        )
        self.emotion_clock = emotion_clock or (
            lambda: datetime.now(timezone.utc)
        )
        self.avatar = avatar
        self.expression_policy = expression_policy
        self.avatar_id = avatar_id
        self.avatar_clock = avatar_clock or (
            lambda: datetime.now(timezone.utc)
        )
        self.voice = voice
        self.voice_style_policy = voice_style_policy
        self.voice_id = voice_id
        self.context_assembler = context_assembler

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

        context.relationship = self._get_relationship_context(context.user_id)

        context.personality = self._get_personality_context(context.user_id)

        context.emotion = self._get_emotion_context(
            context.user_id,
            context.message,
        )
        context.avatar_state = self._get_avatar_state()
        context.voice_context = self._get_voice_context(context.user_id)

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
        definitions = (
            self.tool_definitions()
            if self.tool_definitions is not None
            else []
        )
        companion_context = (
            get_companion_execution_context()
        )
        tasks = (
            self.task_service.list_tasks(state.user_id)
            if self.task_service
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
        if self.context_assembler is not None:
            context = await self.context_assembler.assemble(
                state,
                profile=(
                    companion_context.profile
                    if companion_context is not None
                    else None
                ),
                tools=definitions,
                tasks=tasks,
                avatar_state_factory=self._get_avatar_state,
                voice_context_factory=(
                    lambda: self._get_voice_context(state.user_id)
                ),
                knowledge_context=knowledge_context,
            )
        else:
            personality = self._get_personality_context(
                state.user_id,
                profile=(
                    companion_context.profile
                    if companion_context is not None
                    else None
                ),
            )
            memories = await self.memory.retrieve_all(
                user_id=state.user_id,
            )
            relationship = self._get_relationship_context(state.user_id)
            emotion = self._get_emotion_context(
                state.user_id,
                state.user_message,
            )
            avatar_state = self._get_avatar_state()
            voice_context = self._get_voice_context(state.user_id)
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
            context = AgentContext(
                user_id=state.user_id,
                conversation_id=state.conversation_id,
                message=state.user_message,
                memories=memories,
                personality=personality,
                relationship=relationship,
                avatar_state=avatar_state,
                voice_context=voice_context,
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
            try:
                update_avatar_execution_state(
                    self.avatar_controller.decide(context)
                )
            except Exception:
                logger.exception("Legacy AvatarController failed")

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

    def _get_personality_context(
        self,
        user_id: str,
        *,
        profile: CompanionProfile | None = None,
    ) -> PersonalityContext | None:
        try:
            resolved = profile
            if resolved is None and self.personality is not None:
                if hasattr(self.personality, "get_personality"):
                    resolved = self.personality.get_personality(user_id)
                else:
                    legacy = self.personality.get_profile()
                    resolved = (
                        LegacyPersonalityAdapter().to_companion_profile(legacy)
                    )
            if resolved is None:
                return None
            return self.personality_context_builder.build(resolved)
        except Exception:
            logger.exception(
                "Personality retrieval failed for user %s",
                user_id,
            )
            return None

    def _get_relationship_context(
        self,
        user_id: str,
    ) -> RelationshipContext | None:
        if self.relationship is None:
            return None
        try:
            state = self.relationship.get_relationship(user_id)
            if state is None:
                return None
            return self.relationship_context_builder.build(state)
        except Exception:
            logger.exception(
                "Relationship retrieval failed for user %s",
                user_id,
            )
            return None

    def _get_emotion_context(
        self,
        user_id: str,
        message: str,
    ) -> EmotionContext | None:
        if self.emotion is None or self.emotion_policy is None:
            return None
        try:
            execution_context = get_emotion_execution_context()
            if execution_context is not None:
                if execution_context.user_id != user_id:
                    raise ValueError("Emotion execution context user mismatch")
                if execution_context.candidate is not None:
                    return self.emotion_context_builder.build(
                        execution_context.candidate
                    )

            state = self.emotion.get_emotion(user_id)
            if state is None:
                now = self.emotion_clock()
                state = EmotionState(
                    user_id=user_id,
                    created_at=now,
                    updated_at=now,
                )
            candidate = self.emotion_policy.evaluate(
                state,
                message,
                self.emotion_clock(),
            )
            context = self.emotion_context_builder.build(candidate)
            if execution_context is not None:
                set_candidate_emotion(
                    candidate,
                    base_updated_at=state.updated_at,
                )
            return context
        except Exception:
            logger.exception(
                "Companion emotion evaluation failed for user %s",
                user_id,
            )
            return None

    def _get_avatar_state(self) -> AvatarState | None:
        if self.avatar is None or self.expression_policy is None:
            return None
        try:
            request_avatar = get_avatar_execution_context()
            if request_avatar is not None and request_avatar.candidate_state:
                return request_avatar.candidate_state
            emotion_context = get_emotion_execution_context()
            emotion_candidate = (
                emotion_context.candidate
                if emotion_context is not None
                else None
            )
            if emotion_candidate is None:
                return None
            persisted = self.avatar.get_state(self.avatar_id)
            baseline = persisted
            if baseline is None:
                baseline = AvatarState.default(avatar_id=self.avatar_id)
            candidate = self.expression_policy.map_emotion(
                emotion_candidate,
                baseline,
                now=self.avatar_clock(),
            )
            if request_avatar is not None:
                set_avatar_candidate(
                    candidate,
                    baseline_updated_at=(
                        persisted.updated_at if persisted is not None else None
                    ),
                    baseline_exists=persisted is not None,
                )
            return candidate
        except Exception:
            logger.exception("Avatar evaluation failed for %s", self.avatar_id)
            return None

    def _get_voice_context(self, user_id: str) -> VoiceContext | None:
        if self.voice is None or self.voice_style_policy is None:
            return None
        try:
            request_context = get_voice_execution_context()
            if request_context is not None:
                if request_context.user_id != user_id:
                    raise ValueError("Voice execution context user mismatch")
                if request_context.voice_context is not None:
                    return request_context.voice_context
            profile = self.voice.get_profile(self.voice_id)
            companion_context = get_companion_execution_context()
            personality = (
                companion_context.profile if companion_context is not None else None
            )
            emotion_context = get_emotion_execution_context()
            emotion = emotion_context.candidate if emotion_context is not None else None
            result = VoiceContext(
                profile=profile,
                style=self.voice_style_policy.resolve(personality, profile, emotion),
            )
            if request_context is not None:
                set_voice_context(result)
            return result
        except Exception:
            logger.exception("Voice context evaluation failed for user %s", user_id)
            return None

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

        personality_text = _format_personality(context.personality)
        relationship_text = _format_relationship(context.relationship)

        from app.core.agent.context_formatter import _format_emotion

        emotion_text = _format_emotion(context.emotion)

        return (
            f"Personality:\n"
            f"{personality_text}\n\n"
            f"Relationship:\n"
            f"{relationship_text}\n\n"
            f"Emotion:\n"
            f"{emotion_text}\n\n"
            f"User message:\n"
            f"{context.message}\n\n"
            f"Relevant memory:\n"
            f"{memory_text}"
        )
