from app.core.conversation import ConversationMessage
from app.core.contracts.conversation import ConversationProvider
from app.modules.conversation.provider import (
    StoredConversationProvider,
)


class RecordingConversationService:
    def __init__(self) -> None:
        self.calls = []
        self.messages = [
            ConversationMessage(
                conversation_id="conversation-1",
                user_id="user-a",
                role="user",
                content="hello",
            )
        ]

    def list_conversation_history(
        self,
        conversation_id,
        user_id,
        limit,
        *,
        exclude_message_id=None,
    ):
        self.calls.append(
            (
                conversation_id,
                user_id,
                limit,
                exclude_message_id,
            )
        )
        return list(self.messages)


def test_stored_provider_delegates_exact_context_query():
    service = RecordingConversationService()
    provider = StoredConversationProvider(service)

    assert isinstance(provider, ConversationProvider)
    result = provider.get_recent_messages(
        "conversation-1",
        "user-a",
        exclude_message_id="current",
    )

    assert result == service.messages
    assert result is not service.messages
    assert service.calls == [
        ("conversation-1", "user-a", 10, "current")
    ]
