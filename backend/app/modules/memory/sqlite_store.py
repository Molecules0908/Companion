import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from app.modules.memory.record import MemoryRecord


class SQLiteMemoryStore:
    """SQLite-backed persistent storage for memory records."""

    def __init__(
        self,
        database_path: str | Path,
    ):
        path = Path(database_path)
        path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )
        self.database_path = str(path)
        self._initialize()

    def _initialize(
        self,
    ) -> None:
        connection = sqlite3.connect(
            self.database_path
        )

        try:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS memories (
                    memory_id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    content TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    source TEXT NOT NULL,
                    conversation_id TEXT
                )
                """
            )
            connection.commit()
        finally:
            connection.close()

    def save(
        self,
        record: MemoryRecord,
    ) -> None:
        if record.created_at.utcoffset() is None:
            raise ValueError(
                "created_at must be timezone-aware"
            )

        created_at = record.created_at.astimezone(
            timezone.utc
        )
        connection = sqlite3.connect(
            self.database_path
        )

        try:
            connection.execute(
                """
                INSERT INTO memories (
                    memory_id,
                    user_id,
                    content,
                    created_at,
                    source,
                    conversation_id
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    record.memory_id,
                    record.user_id,
                    record.content,
                    created_at.isoformat(),
                    record.source,
                    record.conversation_id,
                ),
            )
            connection.commit()
        finally:
            connection.close()

    def search(
        self,
        user_id: str,
        query: str,
        limit: int,
    ) -> list[MemoryRecord]:
        connection = sqlite3.connect(
            self.database_path
        )
        connection.row_factory = sqlite3.Row

        try:
            rows = connection.execute(
                """
                SELECT
                    memory_id,
                    user_id,
                    content,
                    created_at,
                    source,
                    conversation_id
                FROM memories
                WHERE user_id = ?
                  AND instr(lower(content), lower(?)) > 0
                ORDER BY created_at DESC
                LIMIT ?
                """,
                (
                    user_id,
                    query,
                    max(limit, 0),
                ),
            ).fetchall()
        finally:
            connection.close()

        return [
            MemoryRecord(
                memory_id=row["memory_id"],
                user_id=row["user_id"],
                content=row["content"],
                created_at=self._parse_created_at(
                    row["created_at"]
                ),
                source=row["source"],
                conversation_id=row["conversation_id"],
            )
            for row in rows
        ]

    def clear(
        self,
        user_id: str,
    ) -> None:
        connection = sqlite3.connect(
            self.database_path
        )

        try:
            connection.execute(
                "DELETE FROM memories WHERE user_id = ?",
                (user_id,),
            )
            connection.commit()
        finally:
            connection.close()

    @staticmethod
    def _parse_created_at(
        value: str,
    ) -> datetime:
        return datetime.fromisoformat(value).astimezone(
            timezone.utc
        )
