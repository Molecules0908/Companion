import sqlite3
import json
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
                    description,
                    tone,
                    traits,
                    communication_style,
                    created_at,
                    updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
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
                    description,
                    tone,
                    traits,
                    communication_style,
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
                    description,
                    tone,
                    traits,
                    communication_style,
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
                    description = ?,
                    tone = ?,
                    traits = ?,
                    communication_style = ?,
                    updated_at = ?
                WHERE companion_id = ?
                """,
                (
                    profile.name,
                    profile.personality,
                    profile.speaking_style,
                    profile.description,
                    profile.tone,
                    json.dumps(
                        profile.traits,
                        ensure_ascii=False,
                    ),
                    profile.communication_style,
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
                    description TEXT NOT NULL DEFAULT '',
                    tone TEXT NOT NULL DEFAULT '',
                    traits TEXT NOT NULL DEFAULT '[]',
                    communication_style TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )
            columns = {
                row["name"]
                for row in connection.execute(
                    "PRAGMA table_info(companion_profiles)"
                ).fetchall()
            }
            additions = {
                "description": "TEXT NOT NULL DEFAULT ''",
                "tone": "TEXT NOT NULL DEFAULT ''",
                "traits": "TEXT NOT NULL DEFAULT '[]'",
                "communication_style": "TEXT NOT NULL DEFAULT ''",
            }
            added_columns: set[str] = set()
            for column, definition in additions.items():
                if column not in columns:
                    connection.execute(
                        f"ALTER TABLE companion_profiles "
                        f"ADD COLUMN {column} {definition}"
                    )
                    added_columns.add(column)
            legacy_mappings = {
                "description": "personality",
                "tone": "speaking_style",
                "communication_style": "speaking_style",
            }
            for target, source in legacy_mappings.items():
                if target in added_columns:
                    connection.execute(
                        f"UPDATE companion_profiles "
                        f"SET {target} = {source}"
                    )
            if "traits" in added_columns:
                rows = connection.execute(
                    """
                    SELECT companion_id, personality
                    FROM companion_profiles
                    """
                ).fetchall()
                for row in rows:
                    traits = [
                        value.strip()
                        for value in row["personality"].split(",")
                        if value.strip()
                    ]
                    connection.execute(
                        """
                        UPDATE companion_profiles
                        SET traits = ?
                        WHERE companion_id = ?
                        """,
                        (
                            json.dumps(
                                traits,
                                ensure_ascii=False,
                            ),
                            row["companion_id"],
                        ),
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
            profile.description,
            profile.tone,
            json.dumps(
                profile.traits,
                ensure_ascii=False,
            ),
            profile.communication_style,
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
            description=values["description"],
            tone=values["tone"],
            traits=tuple(json.loads(values["traits"])),
            communication_style=values["communication_style"],
            created_at=datetime.fromisoformat(
                values["created_at"]
            ).astimezone(UTC),
            updated_at=datetime.fromisoformat(
                values["updated_at"]
            ).astimezone(UTC),
        )
