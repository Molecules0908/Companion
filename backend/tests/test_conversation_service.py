from datetime import UTC, datetime

from app.core.conversation import ConversationMessage
from app.modules.conversation.service import ConversationService


class RecordingConversationStore:
    def __init__(self) -> None:
        self.saved: list[ConversationMessage] = []
        self.list_calls: list[tuple[str, int]] = []
        self.messages: list[ConversationMessage] = []
        self.conversation_calls: list[
            tuple[str, str, int, str | None]
        ] = []

    def save_message(
        self,
        message: ConversationMessage,
    ) -> None:
        self.saved.append(message)

    def get_message(
        self,
        message_id: str,
    ) -> ConversationMessage | None:
        return None

    def list_messages(
        self,
        user_id: str,
        limit: int,
    ) -> list[ConversationMessage]:
        self.list_calls.append((user_id, limit))
        return list(self.messages)

    def list_conversation_messages(
        self,
        conversation_id: str,
        user_id: str,
        limit: int,
        *,
        exclude_message_id: str | None = None,
    ) -> list[ConversationMessage]:
        self.conversation_calls.append(
            (
                conversation_id,
                user_id,
                limit,
                exclude_message_id,
            )
        )
        return list(self.messages)


def test_service_creates_and_saves_message():
    store = RecordingConversationStore()
    service = ConversationService(store)

    message = service.create_message(
        "user-a",
        "user",
        "hello",
    )

    assert message.user_id == "user-a"
    assert message.role == "user"
    assert message.content == "hello"
    assert store.saved == [message]


def test_service_reverses_recent_messages_to_ascending():
    store = RecordingConversationStore()
    newer = ConversationMessage(
        message_id="message-b",
        user_id="user-a",
        role="assistant",
        content="reply",
        created_at=datetime(2026, 1, 2, tzinfo=UTC),
    )
    older = ConversationMessage(
        message_id="message-a",
        user_id="user-a",
        role="user",
        content="hello",
        created_at=datetime(2026, 1, 1, tzinfo=UTC),
    )
    store.messages = [newer, older]
    service = ConversationService(store)

    assert service.list_history("user-a", 2) == [
        older,
        newer,
    ]
    assert store.list_calls == [("user-a", 2)]


def test_service_non_positive_limit_skips_store():
    store = RecordingConversationStore()
    service = ConversationService(store)

    first = service.list_history("user-a", 0)
    second = service.list_history("user-a", -1)

    assert first == []
    assert second == []
    assert first is not second
    assert store.list_calls == []


def test_service_returns_conversation_history_old_to_new():
    store = RecordingConversationStore()
    newer = ConversationMessage(
        conversation_id="conversation-1",
        message_id="message-b",
        user_id="user-a",
        role="assistant",
        content="reply",
        created_at=datetime(2026, 1, 2, tzinfo=UTC),
    )
    older = ConversationMessage(
        conversation_id="conversation-1",
        message_id="message-a",
        user_id="user-a",
        role="user",
        content="hello",
        created_at=datetime(2026, 1, 1, tzinfo=UTC),
    )
    store.messages = [newer, older]
    service = ConversationService(store)

    result = service.list_conversation_history(
        "conversation-1",
        "user-a",
        10,
        exclude_message_id="current",
    )

    assert result == [older, newer]
    assert store.conversation_calls == [
        ("conversation-1", "user-a", 10, "current")
    ]


def test_conversation_history_non_positive_limit_skips_store():
    store = RecordingConversationStore()
    service = ConversationService(store)

    assert service.list_conversation_history(
        "conversation-1",
        "user-a",
        0,
    ) == []
    assert store.conversation_calls == []
