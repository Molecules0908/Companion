from app.core.conversation import ConversationMessage
from app.modules.conversation.store import ConversationStore


class ConversationService:
    """Business operations for persisted conversation history."""

    def __init__(
        self,
        store: ConversationStore,
    ) -> None:
        self.store = store

    def create_message(
        self,
        user_id: str,
        role: str,
        content: str,
        conversation_id: str | None = None,
    ) -> ConversationMessage:
        values = dict(
            user_id=user_id,
            role=role,
            content=content,
        )
        if conversation_id is not None:
            values["conversation_id"] = conversation_id
        message = ConversationMessage(**values)
        self.store.save_message(message)
        return message

    def list_history(
        self,
        user_id: str,
        limit: int,
    ) -> list[ConversationMessage]:
        if limit <= 0:
            return []
        return list(
            reversed(
                self.store.list_messages(user_id, limit)
            )
        )

    def list_conversation_history(
        self,
        conversation_id: str,
        user_id: str,
        limit: int,
        *,
        exclude_message_id: str | None = None,
    ) -> list[ConversationMessage]:
        if limit <= 0:
            return []
        return list(
            reversed(
                self.store.list_conversation_messages(
                    conversation_id,
                    user_id,
                    limit,
                    exclude_message_id=exclude_message_id,
                )
            )
        )
