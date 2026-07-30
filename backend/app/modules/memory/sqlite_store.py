import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from app.core.memory import MemoryItem, MemoryType


class SQLiteMemoryStore:
    """SQLite persistence for immutable MemoryItem snapshots."""

    def __init__(self, database_path: str | Path) -> None:
        self.database_path = Path(database_path)
        self.database_path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )
        self._create_schema()

    def save(self, memory: MemoryItem) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO memory_items (
                    memory_id,
                    user_id,
                    key,
                    value,
                    category,
                    memory_type,
                    importance,
                    created_at,
                    updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                self._values(memory),
            )

    def get(self, memory_id: str) -> MemoryItem | None:
        with self._connect() as connection:
            row = connection.execute(
                """
                SELECT
                    memory_id,
                    user_id,
                    key,
                    value,
                    category,
                    memory_type,
                    importance,
                    created_at,
                    updated_at
                FROM memory_items
                WHERE memory_id = ?
                """,
                (memory_id,),
            ).fetchone()
        return self._row_to_memory(row) if row else None

    def list_by_user(
        self,
        user_id: str,
    ) -> list[MemoryItem]:
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT
                    memory_id,
                    user_id,
                    key,
                    value,
                    category,
                    memory_type,
                    importance,
                    created_at,
                    updated_at
                FROM memory_items
                WHERE user_id = ?
                ORDER BY created_at DESC, memory_id DESC
                """,
                (user_id,),
            ).fetchall()
        return [self._row_to_memory(row) for row in rows]

    def find(
        self,
        user_id: str,
        key: str,
    ) -> MemoryItem | None:
        with self._connect() as connection:
            row = connection.execute(
                """
                SELECT
                    memory_id,
                    user_id,
                    key,
                    value,
                    category,
                    memory_type,
                    importance,
                    created_at,
                    updated_at
                FROM memory_items
                WHERE user_id = ? AND key = ?
                ORDER BY created_at DESC
                LIMIT 1
                """,
                (user_id, key),
            ).fetchone()
        return self._row_to_memory(row) if row else None

    def update(self, memory: MemoryItem) -> None:
        with self._connect() as connection:
            cursor = connection.execute(
                """
                UPDATE memory_items
                SET
                    user_id = ?,
                    key = ?,
                    value = ?,
                    category = ?,
                    memory_type = ?,
                    importance = ?,
                    updated_at = ?
                WHERE memory_id = ?
                """,
                (
                    memory.user_id,
                    memory.key,
                    memory.value,
                    memory.category,
                    memory.memory_type.value,
                    memory.importance,
                    self._serialize(memory.updated_at),
                    memory.memory_id,
                ),
            )
            if cursor.rowcount == 0:
                raise KeyError(memory.memory_id)

    def delete(self, memory_id: str) -> None:
        with self._connect() as connection:
            cursor = connection.execute(
                "DELETE FROM memory_items WHERE memory_id = ?",
                (memory_id,),
            )
            if cursor.rowcount == 0:
                raise KeyError(memory_id)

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
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS memory_items (
                    memory_id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    key TEXT NOT NULL,
                    value TEXT NOT NULL,
                    category TEXT NOT NULL,
                    memory_type TEXT NOT NULL DEFAULT 'LONG_TERM',
                    importance REAL NOT NULL DEFAULT 0.5,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )
            columns = {
                row["name"]
                for row in connection.execute(
                    "PRAGMA table_info(memory_items)"
                ).fetchall()
            }
            if "memory_type" not in columns:
                connection.execute(
                    "ALTER TABLE memory_items "
                    "ADD COLUMN memory_type TEXT NOT NULL "
                    "DEFAULT 'LONG_TERM'"
                )
            if "importance" not in columns:
                connection.execute(
                    "ALTER TABLE memory_items "
                    "ADD COLUMN importance REAL NOT NULL DEFAULT 0.5"
                )

    @classmethod
    def _values(
        cls,
        memory: MemoryItem,
    ) -> tuple[object, ...]:
        return (
            memory.memory_id,
            memory.user_id,
            memory.key,
            memory.value,
            memory.category,
            memory.memory_type.value,
            memory.importance,
            cls._serialize(memory.created_at),
            cls._serialize(memory.updated_at),
        )

    @staticmethod
    def _serialize(value: datetime) -> str:
        return value.astimezone(UTC).isoformat()

    @staticmethod
    def _row_to_memory(row: sqlite3.Row) -> MemoryItem:
        values: dict[str, Any] = dict(row)
        return MemoryItem(
            memory_id=values["memory_id"],
            user_id=values["user_id"],
            key=values["key"],
            value=values["value"],
            category=values["category"],
            memory_type=MemoryType(values["memory_type"]),
            importance=float(values["importance"]),
            created_at=datetime.fromisoformat(
                values["created_at"]
            ).astimezone(UTC),
            updated_at=datetime.fromisoformat(
                values["updated_at"]
            ).astimezone(UTC),
        )
