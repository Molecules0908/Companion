import sqlite3
import json
from dataclasses import asdict
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from app.core.companion import (
    AvatarReference,
    CompanionProfile,
    VoiceReference,
)
from app.core.companion.personality import PersonalityTraits, SpeakingStyle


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
                    identity,
                    traits_json,
                    style_json,
                    behavior_rules_json,
                    preferences_json,
                    voice_reference_json,
                    avatar_reference_json,
                    created_at,
                    updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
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
                    identity,
                    traits_json,
                    style_json,
                    behavior_rules_json,
                    preferences_json,
                    voice_reference_json,
                    avatar_reference_json,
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
                    identity,
                    traits_json,
                    style_json,
                    behavior_rules_json,
                    preferences_json,
                    voice_reference_json,
                    avatar_reference_json,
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
                    identity = ?,
                    traits_json = ?,
                    style_json = ?,
                    behavior_rules_json = ?,
                    preferences_json = ?,
                    voice_reference_json = ?,
                    avatar_reference_json = ?,
                    updated_at = ?
                WHERE companion_id = ?
                """,
                (
                    profile.name,
                    profile.personality,
                    profile.speaking_style,
                    profile.identity,
                    json.dumps(asdict(profile.traits), ensure_ascii=False),
                    json.dumps(asdict(profile.style), ensure_ascii=False),
                    json.dumps(profile.behavior_rules, ensure_ascii=False),
                    json.dumps(profile.preferences, ensure_ascii=False),
                    self._serialize_reference(profile.voice_reference),
                    self._serialize_reference(profile.avatar_reference),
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
                    identity TEXT NOT NULL DEFAULT '温暖可靠的 AI 伙伴',
                    traits_json TEXT NOT NULL DEFAULT '{}',
                    style_json TEXT NOT NULL DEFAULT '{}',
                    behavior_rules_json TEXT NOT NULL DEFAULT '[]',
                    preferences_json TEXT NOT NULL DEFAULT '[]',
                    voice_reference_json TEXT DEFAULT NULL,
                    avatar_reference_json TEXT DEFAULT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )
            columns = {
                row[1]
                for row in connection.execute(
                    "PRAGMA table_info(companion_profiles)"
                )
            }
            additions = {
                "identity": "TEXT NOT NULL DEFAULT '温暖可靠的 AI 伙伴'",
                "traits_json": "TEXT NOT NULL DEFAULT '{}'",
                "style_json": "TEXT NOT NULL DEFAULT '{}'",
                "behavior_rules_json": "TEXT NOT NULL DEFAULT '[]'",
                "preferences_json": "TEXT NOT NULL DEFAULT '[]'",
                "voice_reference_json": "TEXT DEFAULT NULL",
                "avatar_reference_json": "TEXT DEFAULT NULL",
            }
            for name, definition in additions.items():
                if name not in columns:
                    connection.execute(
                        f"ALTER TABLE companion_profiles ADD COLUMN {name} {definition}"
                    )

    @classmethod
    def _values(
        cls,
        profile: CompanionProfile,
    ) -> tuple[Any, ...]:
        return (
            profile.companion_id,
            profile.name,
            profile.personality,
            profile.speaking_style,
            profile.identity,
            json.dumps(asdict(profile.traits), ensure_ascii=False),
            json.dumps(asdict(profile.style), ensure_ascii=False),
            json.dumps(profile.behavior_rules, ensure_ascii=False),
            json.dumps(profile.preferences, ensure_ascii=False),
            cls._serialize_reference(profile.voice_reference),
            cls._serialize_reference(profile.avatar_reference),
            cls._serialize(profile.created_at),
            cls._serialize(profile.updated_at),
        )

    @staticmethod
    def _serialize(value: datetime) -> str:
        return value.astimezone(UTC).isoformat()

    @staticmethod
    def _serialize_reference(value: object | None) -> str | None:
        return (
            json.dumps(asdict(value), ensure_ascii=False)
            if value is not None
            else None
        )

    @staticmethod
    def _row_to_profile(
        row: sqlite3.Row,
    ) -> CompanionProfile:
        values: dict[str, Any] = dict(row)
        style_data = json.loads(values["style_json"])
        return CompanionProfile(
            companion_id=values["companion_id"],
            name=values["name"],
            personality=values["personality"],
            speaking_style=values["speaking_style"],
            identity=values["identity"],
            traits=PersonalityTraits(**json.loads(values["traits_json"])),
            style=(
                SpeakingStyle(**style_data)
                if style_data
                else None
            ),
            behavior_rules=tuple(json.loads(values["behavior_rules_json"])),
            preferences=tuple(json.loads(values["preferences_json"])),
            voice_reference=(
                VoiceReference(**json.loads(values["voice_reference_json"]))
                if values["voice_reference_json"] is not None
                else None
            ),
            avatar_reference=(
                AvatarReference(**json.loads(values["avatar_reference_json"]))
                if values["avatar_reference_json"] is not None
                else None
            ),
            created_at=datetime.fromisoformat(
                values["created_at"]
            ).astimezone(UTC),
            updated_at=datetime.fromisoformat(
                values["updated_at"]
            ).astimezone(UTC),
        )
