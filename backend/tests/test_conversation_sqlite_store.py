import sqlite3
from datetime import UTC, datetime, timedelta

import pytest

from app.core.conversation import ConversationMessage
from app.modules.conversation.sqlite_store import (
    SQLiteConversationStore,
)


def make_message(
    user_id: str,
    role: str,
    content: str,
    created_at: datetime,
    message_id: str,
    conversation_id: str = "conversation-1",
) -> ConversationMessage:
    return ConversationMessage(
        message_id=message_id,
        conversation_id=conversation_id,
        user_id=user_id,
        role=role,
        content=content,
        created_at=created_at,
    )


def test_sqlite_store_saves_gets_and_recovers(tmp_path):
    path = tmp_path / "conversation.db"
    message = make_message(
        "user-a",
        "user",
        "hello",
        datetime.now(UTC),
        "message-1",
    )
    SQLiteConversationStore(path).save_message(message)

    restored = SQLiteConversationStore(path).get_message(
        message.message_id
    )

    assert restored == message
    assert restored is not None
    assert restored.created_at.tzinfo is UTC
    assert restored.conversation_id == "conversation-1"
    assert SQLiteConversationStore(path).get_message(
        "missing"
    ) is None


def test_sqlite_store_lists_recent_user_messages_desc(
    tmp_path,
):
    store = SQLiteConversationStore(
        tmp_path / "conversation.db"
    )
    now = datetime.now(UTC)
    oldest = make_message(
        "user-a",
        "user",
        "oldest",
        now - timedelta(minutes=1),
        "message-a",
    )
    same_time_a = make_message(
        "user-a",
        "user",
        "same-a",
        now,
        "message-a2",
    )
    same_time_b = make_message(
        "user-a",
        "assistant",
        "same-b",
        now,
        "message-b2",
    )
    other = make_message(
        "user-b",
        "user",
        "private",
        now + timedelta(minutes=1),
        "message-z",
    )
    for message in (oldest, same_time_a, same_time_b, other):
        store.save_message(message)

    assert store.list_messages("user-a", 2) == [
        same_time_b,
        same_time_a,
    ]
    assert store.list_messages("user-b", 10) == [other]
    assert store.list_messages("missing", 10) == []


def test_sqlite_store_lists_conversation_with_dual_isolation(
    tmp_path,
):
    store = SQLiteConversationStore(
        tmp_path / "conversation.db"
    )
    now = datetime.now(UTC)
    older = make_message(
        "user-a",
        "user",
        "older",
        now - timedelta(minutes=1),
        "message-a",
    )
    current = make_message(
        "user-a",
        "user",
        "current",
        now,
        "message-c",
    )
    other_conversation = make_message(
        "user-a",
        "assistant",
        "other conversation",
        now,
        "message-d",
        "conversation-2",
    )
    other_user = make_message(
        "user-b",
        "assistant",
        "private",
        now,
        "message-e",
    )
    for message in (
        older,
        current,
        other_conversation,
        other_user,
    ):
        store.save_message(message)

    assert store.list_conversation_messages(
        "conversation-1",
        "user-a",
        10,
        exclude_message_id="message-c",
    ) == [older]
    assert store.list_conversation_messages(
        "conversation-2",
        "user-a",
        10,
    ) == [other_conversation]
    assert store.list_conversation_messages(
        "conversation-1",
        "user-b",
        10,
    ) == [other_user]
    assert store.list_conversation_messages(
        "conversation-1",
        "user-c",
        10,
    ) == []


def test_sqlite_store_migrates_legacy_schema_without_data_loss(
    tmp_path,
):
    path = tmp_path / "conversation.db"
    created_at = datetime.now(UTC)
    with sqlite3.connect(path) as connection:
        connection.execute(
            """
            CREATE TABLE conversation_messages (
                message_id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        connection.execute(
            """
            INSERT INTO conversation_messages
                (message_id, user_id, role, content, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                "legacy-message",
                "user-a",
                "user",
                "legacy content",
                created_at.isoformat(),
            ),
        )

    store = SQLiteConversationStore(path)
    restored = store.get_message("legacy-message")

    assert restored is not None
    assert restored.content == "legacy content"
    assert restored.conversation_id == "legacy:user-a"
    with sqlite3.connect(path) as connection:
        columns = {
            row[1]: row
            for row in connection.execute(
                "PRAGMA table_info(conversation_messages)"
            )
        }
    assert columns["conversation_id"][3] == 1


def test_sqlite_store_rejects_invalid_persisted_role(tmp_path):
    path = tmp_path / "conversation.db"
    store = SQLiteConversationStore(path)
    with sqlite3.connect(path) as connection:
        connection.execute(
            """
            INSERT INTO conversation_messages (
                message_id,
                conversation_id,
                user_id,
                role,
                content,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                "invalid-1",
                "conversation-1",
                "user-a",
                "system",
                "bad",
                datetime.now(UTC).isoformat(),
            ),
        )

    with pytest.raises(
        ValueError,
        match="^Unsupported conversation role: system$",
    ):
        store.get_message("invalid-1")
