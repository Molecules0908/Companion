import json
import re
import sqlite3
from collections.abc import Mapping
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from app.memory.models import Memory
from app.memory.repository import MemoryRepository
from app.memory.types import MemoryType


def _json_value(value: Any) -> Any:
    if isinstance(value, Mapping):
        return {key: _json_value(item) for key, item in value.items()}
    if isinstance(value, tuple):
        return [_json_value(item) for item in value]
    return value


def _search_terms(query: str) -> tuple[str, ...]:
    terms: list[str] = []
    for token in re.findall(r"[A-Za-z0-9_]+|[\u4e00-\u9fff]+", query):
        if token.isascii() or len(token) <= 2:
            terms.append(token)
        else:
            terms.extend(token[index:index + 2] for index in range(len(token) - 1))
    return tuple(dict.fromkeys(term.casefold() for term in terms if term))


class SQLiteMemoryRepository(MemoryRepository):
    """SQLite persistence adapter for immutable Memory snapshots."""

    def __init__(self, database_path: str | Path) -> None:
        self.database_path = Path(database_path)
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize_schema()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.database_path)
        connection.row_factory = sqlite3.Row
        return connection

    def _initialize_schema(self) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS memory_entries (
                    id TEXT PRIMARY KEY,
                    type TEXT NOT NULL,
                    content TEXT NOT NULL,
                    importance REAL NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    metadata_json TEXT NOT NULL
                )
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS memory_schema_migrations (
                    name TEXT PRIMARY KEY,
                    applied_at TEXT NOT NULL
                )
                """
            )
            self._migrate_legacy_memories(connection)
            connection.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_memory_entries_importance
                ON memory_entries (importance DESC, updated_at DESC)
                """
            )

    @staticmethod
    def _migrate_legacy_memories(connection: sqlite3.Connection) -> None:
        migration_name = "import_memory_items_v1"
        applied = connection.execute(
            "SELECT 1 FROM memory_schema_migrations WHERE name = ?",
            (migration_name,),
        ).fetchone()
        if applied is not None:
            return
        legacy_table = connection.execute(
            """
            SELECT 1 FROM sqlite_master
            WHERE type = 'table' AND name = 'memory_items'
            """
        ).fetchone()
        if legacy_table is None:
            return
        rows = connection.execute(
            """
            SELECT memory_id, user_id, key, value, category,
                   created_at, updated_at
            FROM memory_items
            """
        ).fetchall()
        type_mapping = {
            "preference": MemoryType.PREFERENCE.value,
            "experience": MemoryType.EXPERIENCE.value,
            "relationship": MemoryType.RELATIONSHIP.value,
            "instruction": MemoryType.INSTRUCTION.value,
        }
        for row in rows:
            metadata = json.dumps(
                {
                    "user_id": row["user_id"],
                    "key": row["key"],
                    "category": row["category"],
                },
                ensure_ascii=False,
                separators=(",", ":"),
            )
            connection.execute(
                """
                INSERT OR IGNORE INTO memory_entries (
                    id, type, content, importance,
                    created_at, updated_at, metadata_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    row["memory_id"],
                    type_mapping.get(row["category"], MemoryType.FACT.value),
                    row["value"],
                    0.5,
                    row["created_at"],
                    row["updated_at"],
                    metadata,
                ),
            )
        connection.execute(
            """
            INSERT INTO memory_schema_migrations (name, applied_at)
            VALUES (?, ?)
            """,
            (migration_name, datetime.now(UTC).isoformat()),
        )
    def save(self, memory: Memory) -> None:
        metadata_json = json.dumps(
            _json_value(memory.metadata),
            ensure_ascii=False,
            separators=(",", ":"),
        )
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO memory_entries (
                    id, type, content, importance,
                    created_at, updated_at, metadata_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    type = excluded.type,
                    content = excluded.content,
                    importance = excluded.importance,
                    created_at = excluded.created_at,
                    updated_at = excluded.updated_at,
                    metadata_json = excluded.metadata_json
                """,
                (
                    memory.id,
                    memory.type.value,
                    memory.content,
                    memory.importance,
                    memory.created_at.isoformat(),
                    memory.updated_at.isoformat(),
                    metadata_json,
                ),
            )

    def get(self, memory_id: str) -> Memory | None:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT * FROM memory_entries WHERE id = ?",
                (memory_id,),
            ).fetchone()
        return None if row is None else self._row_to_memory(row)

    def search(
        self,
        query: str,
        *,
        user_id: str | None = None,
        limit: int = 10,
    ) -> list[Memory]:
        if limit <= 0:
            return []
        terms = _search_terms(query)
        statement = "SELECT * FROM memory_entries WHERE "
        parameters: list[Any] = []
        if terms:
            statement += "(" + " OR ".join(
                "lower(content) LIKE ?" for _term in terms
            ) + ")"
            parameters.extend(f"%{term}%" for term in terms)
        else:
            statement += "1 = 1"
        if user_id is not None:
            statement += " AND json_extract(metadata_json, '$.user_id') = ?"
            parameters.append(user_id)
        statement += " ORDER BY importance DESC, updated_at DESC LIMIT ?"
        parameters.append(limit)
        with self._connect() as connection:
            rows = connection.execute(statement, parameters).fetchall()
        return [self._row_to_memory(row) for row in rows]

    def delete(self, memory_id: str) -> bool:
        with self._connect() as connection:
            cursor = connection.execute(
                "DELETE FROM memory_entries WHERE id = ?",
                (memory_id,),
            )
        return cursor.rowcount > 0

    @staticmethod
    def _row_to_memory(row: sqlite3.Row) -> Memory:
        return Memory(
            id=row["id"],
            type=MemoryType(row["type"]),
            content=row["content"],
            importance=row["importance"],
            created_at=datetime.fromisoformat(row["created_at"]),
            updated_at=datetime.fromisoformat(row["updated_at"]),
            metadata=json.loads(row["metadata_json"]),
        )
