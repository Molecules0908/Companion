from typing import Protocol, runtime_checkable

from app.core.conversation import ConversationMessage


@runtime_checkable
class ConversationProvider(Protocol):
    """Read recent messages for one user conversation."""

    def get_recent_messages(
        self,
        conversation_id: str,
        user_id: str,
        limit: int = 10,
        exclude_message_id: str | None = None,
    ) -> list[ConversationMessage]: ...
