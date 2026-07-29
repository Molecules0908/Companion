import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from app.core.companion import CompanionProfile


class SQLiteCompanionStore:
    """SQLite persistence for CompanionProfile snapshots."""

    def __init__(self, database_path: str | Path) -> None:
        self.database_path = Path(database_path)
        self.database_path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )
        self._create_schema()

    def save(self, profile: CompanionProfile) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO companion_profiles (
                    companion_id,
                    name,
                    personality,
                    speaking_style,
                    created_at,
                    updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                self._values(profile),
            )

    def get(
        self,
        companion_id: str,
    ) -> CompanionProfile | None:
        with self._connect() as connection:
            row = connection.execute(
                """
                SELECT
                    companion_id,
                    name,
                    personality,
                    speaking_style,
                    created_at,
                    updated_at
                FROM companion_profiles
                WHERE companion_id = ?
                """,
                (companion_id,),
            ).fetchone()
        return self._row_to_profile(row) if row else None

    def get_default(self) -> CompanionProfile | None:
        with self._connect() as connection:
            row = connection.execute(
                """
                SELECT
                    companion_id,
                    name,
                    personality,
                    speaking_style,
                    created_at,
                    updated_at
                FROM companion_profiles
                ORDER BY created_at ASC, companion_id ASC
                LIMIT 1
                """
            ).fetchone()
        return self._row_to_profile(row) if row else None

    def update(self, profile: CompanionProfile) -> None:
        with self._connect() as connection:
            cursor = connection.execute(
                """
                UPDATE companion_profiles
                SET
                    name = ?,
                    personality = ?,
                    speaking_style = ?,
                    updated_at = ?
                WHERE companion_id = ?
                """,
                (
                    profile.name,
                    profile.personality,
                    profile.speaking_style,
                    self._serialize(profile.updated_at),
                    profile.companion_id,
                ),
            )
            if cursor.rowcount == 0:
                raise KeyError(profile.companion_id)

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
                CREATE TABLE IF NOT EXISTS companion_profiles (
                    companion_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    personality TEXT NOT NULL,
                    speaking_style TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )

    @classmethod
    def _values(
        cls,
        profile: CompanionProfile,
    ) -> tuple[str, ...]:
        return (
            profile.companion_id,
            profile.name,
            profile.personality,
            profile.speaking_style,
            cls._serialize(profile.created_at),
            cls._serialize(profile.updated_at),
        )

    @staticmethod
    def _serialize(value: datetime) -> str:
        return value.astimezone(UTC).isoformat()

    @staticmethod
    def _row_to_profile(
        row: sqlite3.Row,
    ) -> CompanionProfile:
        values: dict[str, Any] = dict(row)
        return CompanionProfile(
            companion_id=values["companion_id"],
            name=values["name"],
            personality=values["personality"],
            speaking_style=values["speaking_style"],
            created_at=datetime.fromisoformat(
                values["created_at"]
            ).astimezone(UTC),
            updated_at=datetime.fromisoformat(
                values["updated_at"]
            ).astimezone(UTC),
        )
