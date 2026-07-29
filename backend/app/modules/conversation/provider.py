from app.core.conversation import ConversationMessage
from app.modules.conversation.service import ConversationService


class StoredConversationProvider:
    """ConversationProvider backed by ConversationService."""

    def __init__(
        self,
        service: ConversationService,
    ) -> None:
        self.service = service

    def get_recent_messages(
        self,
        conversation_id: str,
        user_id: str,
        limit: int = 10,
        exclude_message_id: str | None = None,
    ) -> list[ConversationMessage]:
        return self.service.list_conversation_history(
            conversation_id,
            user_id,
            limit,
            exclude_message_id=exclude_message_id,
        )
