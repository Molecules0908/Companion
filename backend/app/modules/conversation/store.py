from typing import Protocol

from app.core.conversation import ConversationMessage


class ConversationStore(Protocol):
    """Persistence contract for conversation messages."""

    def save_message(
        self,
        message: ConversationMessage,
    ) -> None: ...

    def get_message(
        self,
        message_id: str,
    ) -> ConversationMessage | None: ...

    def list_messages(
        self,
        user_id: str,
        limit: int,
    ) -> list[ConversationMessage]: ...

    def list_conversation_messages(
        self,
        conversation_id: str,
        user_id: str,
        limit: int,
        *,
        exclude_message_id: str | None = None,
    ) -> list[ConversationMessage]: ...
