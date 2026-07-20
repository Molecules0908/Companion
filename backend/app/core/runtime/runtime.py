import logging
from uuid import uuid4

from app.core.context.conversation_context import ConversationContext
from app.core.events import (
    ConversationTurnCompleted,
    ConversationTurnFailed,
    ConversationTurnStarted,
    Event,
    EventBus,
)
from app.core.orchestrator.orchestrator import ConversationOrchestrator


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
    ):
        self.orchestrator = orchestrator
        self.event_bus = event_bus

    async def chat(
        self,
        user_id: str,
        message: str,
    ) -> str:
        """
        Handle one conversation turn.
        """

        conversation_id = str(uuid4())

        await self._publish_notification(
            ConversationTurnStarted(
                conversation_id=conversation_id,
                user_id=user_id,
                message=message,
            )
        )

        context = ConversationContext(
            user_id=user_id,
            message=message,
        )

        try:
            response = await self.orchestrator.handle(
                context
            )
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
