from collections.abc import Callable

from app.core.context.conversation_context import ConversationContext
from app.core.agent.context import AgentContext
from app.core.agent.context_formatter import build_prompt_context
from app.core.agent.models import AgentDecision
from app.core.agent.state import AgentState
from app.core.contracts.memory import MemoryProvider
from app.core.contracts.llm import LLMProvider
from app.core.contracts.output import OutputAdapter
from app.core.orchestrator.decision_parser import (
    parse_agent_decision,
)
from app.core.planning.models import PlanningDecision
from app.core.planning.planner import Planner
from app.core.tools.definition import ToolDefinition

from app.modules.personality.provider import PersonalityProvider
from app.modules.emotion.provider import EmotionProvider
from app.modules.planning.bridge import PlanTaskBridge
from app.modules.task.service import TaskService
from app.core.task.step import TaskStep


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

    async def handle(
        self,
        context: ConversationContext,
    ) -> str:
        """
        Process one conversation turn.
        """

        memories = await self.memory.retrieve(
            user_id=context.user_id,
            query=context.message,
        )

        context.memories = memories

        if self.personality:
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

        memories = await self.memory.retrieve(
            user_id=state.user_id,
            query=state.user_message,
        )
        definitions = (
            self.tool_definitions()
            if self.tool_definitions is not None
            else []
        )
        personality = (
            self.personality.get_profile()
            if self.personality
            else None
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
        context = AgentContext(
            user_id=state.user_id,
            conversation_id=state.conversation_id,
            message=state.user_message,
            memories=memories,
            personality=personality,
            emotion=emotion,
            tools=definitions,
            observations=list(state.tool_results),
            tasks=tasks,
        )
        prompt = build_prompt_context(context)
        output = await self.llm.generate(prompt)

        return parse_agent_decision(output)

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
                f"Name: {context.personality.name}\n"
                f"Style: {context.personality.style}\n"
                f"Traits: "
                f"{', '.join(context.personality.traits)}"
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
