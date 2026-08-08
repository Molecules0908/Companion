import logging
from collections.abc import Awaitable, Callable
from uuid import uuid4

from app.core.agent.controller import AgentController
from app.core.context.conversation_context import ConversationContext
from app.core.events import (
    ConversationTurnCompleted,
    ConversationTurnFailed,
    ConversationTurnStarted,
    Event,
    EventBus,
)
from app.core.orchestrator.orchestrator import ConversationOrchestrator
from app.modules.proactive.models import TriggerSignal
from app.modules.proactive.runtime import (
    ProactiveExecutionResult,
    ProactiveExecutionStatus,
    ProactiveRuntime,
)


logger = logging.getLogger(__name__)


class CompanionRuntime:
    """
    Main runtime entry of Companion.

    Runtime connects external input
    with conversation orchestration.
    """

    def __init__(
        self,
        orchestrator: ConversationOrchestrator,
        event_bus: EventBus,
        agent_controller: AgentController | None = None,
        proactive_runtime: ProactiveRuntime | None = None,
    ):
        self.orchestrator = orchestrator
        self.event_bus = event_bus
        self.agent_controller = agent_controller
        self.proactive_runtime = proactive_runtime

    async def submit_proactive(
        self,
        trigger: TriggerSignal,
    ) -> ProactiveExecutionResult:
        """Submit one explicit trigger without creating a chat turn."""

        if self.proactive_runtime is None:
            return ProactiveExecutionResult(
                status=ProactiveExecutionStatus.SUPPRESSED,
                reason="runtime_not_configured",
            )
        return await self.proactive_runtime.submit(trigger)

    async def chat(
        self,
        user_id: str,
        message: str,
    ) -> str:
        """
        Handle one conversation turn.
        """

        async def handle_turn(
            conversation_id: str,
        ) -> str:
            context = ConversationContext(
                user_id=user_id,
                message=message,
            )

            return await self.orchestrator.handle(
                context
            )

        return await self._run_conversation_turn(
            user_id=user_id,
            message=message,
            operation=handle_turn,
        )

    async def agent_chat(
        self,
        user_id: str,
        message: str,
    ) -> str:
        """Handle one conversation turn in agent mode."""

        if self.agent_controller is None:
            raise RuntimeError(
                "AgentController is not configured"
            )

        async def run_agent(
            conversation_id: str,
        ) -> str:
            return await self.agent_controller.run(
                user_id=user_id,
                conversation_id=conversation_id,
                message=message,
            )

        return await self._run_conversation_turn(
            user_id=user_id,
            message=message,
            operation=run_agent,
        )

    async def _run_conversation_turn(
        self,
        *,
        user_id: str,
        message: str,
        operation: Callable[[str], Awaitable[str]],
    ) -> str:
        conversation_id = str(uuid4())

        await self._publish_notification(
            ConversationTurnStarted(
                conversation_id=conversation_id,
                user_id=user_id,
                message=message,
            )
        )

        try:
            response = await operation(conversation_id)
        except Exception as error:
            await self._publish_notification(
                ConversationTurnFailed(
                    conversation_id=conversation_id,
                    user_id=user_id,
                    message=message,
                    error_type=type(error).__name__,
                    error_message=str(error),
                )
            )
            raise

        await self._publish_notification(
            ConversationTurnCompleted(
                conversation_id=conversation_id,
                user_id=user_id,
                message=message,
                response=response,
            )
        )

        return response

    async def _publish_notification(
        self,
        event: Event,
    ) -> None:
        try:
            await self.event_bus.publish(event)
        except Exception:
            logger.exception(
                "Event notification failed",
                extra={
                    "event_id": event.event_id,
                },
            )
