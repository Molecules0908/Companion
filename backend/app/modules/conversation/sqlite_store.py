import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from app.core.conversation import ConversationMessage


class SQLiteConversationStore:
    """SQLite persistence for ConversationMessage snapshots."""

    def __init__(self, database_path: str | Path) -> None:
        self.database_path = Path(database_path)
        self.database_path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )
        self._create_schema()

    def save_message(
        self,
        message: ConversationMessage,
    ) -> None:
        with self._connect() as connection:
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
                    message.message_id,
                    message.conversation_id,
                    message.user_id,
                    message.role,
                    message.content,
                    self._serialize(message.created_at),
                ),
            )

    def get_message(
        self,
        message_id: str,
    ) -> ConversationMessage | None:
        with self._connect() as connection:
            row = connection.execute(
                """
                SELECT
                    message_id,
                    conversation_id,
                    user_id,
                    role,
                    content,
                    created_at
                FROM conversation_messages
                WHERE message_id = ?
                """,
                (message_id,),
            ).fetchone()
        return self._row_to_message(row) if row else None

    def list_messages(
        self,
        user_id: str,
        limit: int,
    ) -> list[ConversationMessage]:
        if limit <= 0:
            return []
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT
                    message_id,
                    conversation_id,
                    user_id,
                    role,
                    content,
                    created_at
                FROM conversation_messages
                WHERE user_id = ?
                ORDER BY created_at DESC, message_id DESC
                LIMIT ?
                """,
                (user_id, limit),
            ).fetchall()
        return [self._row_to_message(row) for row in rows]

    def list_conversation_messages(
        self,
        conversation_id: str,
        user_id: str,
        limit: int,
        *,
        exclude_message_id: str | None = None,
    ) -> list[ConversationMessage]:
        if limit <= 0:
            return []
        exclusion = (
            "AND message_id != ?"
            if exclude_message_id is not None
            else ""
        )
        parameters: tuple[str | int, ...] = (
            (conversation_id, user_id, exclude_message_id, limit)
            if exclude_message_id is not None
            else (conversation_id, user_id, limit)
        )
        with self._connect() as connection:
            rows = connection.execute(
                f"""
                SELECT
                    message_id,
                    conversation_id,
                    user_id,
                    role,
                    content,
                    created_at
                FROM conversation_messages
                WHERE conversation_id = ?
                  AND user_id = ?
                  {exclusion}
                ORDER BY created_at DESC, message_id DESC
                LIMIT ?
                """,
                parameters,
            ).fetchall()
        return [self._row_to_message(row) for row in rows]

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self.database_path)
        connection.row_factory = sqlite3.Row
        try:
            with connection:
                yield connection
        finally:
            connection.close()

    def _create_schema(self) -> None:
        with self._connect() as connection:
            exists = connection.execute(
                """
                SELECT 1
                FROM sqlite_master
                WHERE type = 'table'
                  AND name = 'conversation_messages'
                """
            ).fetchone()
            if exists is None:
                self._create_table(connection)
                return
            columns = {
                row["name"]
                for row in connection.execute(
                    "PRAGMA table_info(conversation_messages)"
                )
            }
            if "conversation_id" not in columns:
                self._migrate_legacy_table(connection)

    @staticmethod
    def _create_table(
        connection: sqlite3.Connection,
    ) -> None:
        connection.execute(
            """
            CREATE TABLE conversation_messages (
                message_id TEXT PRIMARY KEY,
                conversation_id TEXT NOT NULL,
                user_id TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )

    @classmethod
    def _migrate_legacy_table(
        cls,
        connection: sqlite3.Connection,
    ) -> None:
        connection.execute(
            """
            ALTER TABLE conversation_messages
            RENAME TO conversation_messages_legacy
            """
        )
        cls._create_table(connection)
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
            SELECT
                message_id,
                'legacy:' || user_id,
                user_id,
                role,
                content,
                created_at
            FROM conversation_messages_legacy
            """
        )
        connection.execute(
            "DROP TABLE conversation_messages_legacy"
        )

    @staticmethod
    def _serialize(value: datetime) -> str:
        return value.astimezone(UTC).isoformat()

    @staticmethod
    def _row_to_message(
        row: sqlite3.Row,
    ) -> ConversationMessage:
        values: dict[str, Any] = dict(row)
        return ConversationMessage(
            message_id=values["message_id"],
            conversation_id=values["conversation_id"],
            user_id=values["user_id"],
            role=values["role"],
            content=values["content"],
            created_at=datetime.fromisoformat(
                values["created_at"]
            ).astimezone(UTC),
        )
