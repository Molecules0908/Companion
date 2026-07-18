from app.core.context.conversation_context import ConversationContext
from app.core.orchestrator.orchestrator import ConversationOrchestrator


class CompanionRuntime:
    """
    Main runtime entry of Companion.

    Runtime connects external input
    with conversation orchestration.
    """

    def __init__(
        self,
        orchestrator: ConversationOrchestrator,
    ):
        self.orchestrator = orchestrator

    async def chat(
        self,
        user_id: str,
        message: str,
    ) -> str:
        """
        Handle one conversation turn.
        """

        context = ConversationContext(
            user_id=user_id,
            message=message,
        )

        return await self.orchestrator.handle(
            context
        )