from app.core.events import ConversationTurnCompleted
from app.modules.memory.record import MemoryRecord
from app.modules.memory.service import MemoryService


class ConversationTurnCompletedHandler:
    """Store completed conversation turns as long-term memory."""

    def __init__(
        self,
        service: MemoryService,
    ):
        self.service = service

    async def __call__(
        self,
        event: ConversationTurnCompleted,
    ) -> None:
        self.service.remember(
            MemoryRecord(
                user_id=event.user_id,
                content=(
                    f"User: {event.message}\n"
                    f"Assistant: {event.response}"
                ),
                source="conversation_turn",
                conversation_id=event.conversation_id,
            )
        )
