from collections.abc import Callable, Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
import json
from pathlib import Path
import sqlite3

from app.core.avatar import AvatarState
from app.modules.avatar.profile import AvatarProfile


class SQLiteAvatarRepository:
    """Independent SQLite persistence keyed by avatar_id."""

    def __init__(self, database_path: str | Path) -> None:
        self.database_path = Path(database_path)
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        self._create_schema()

    def get_profile(self, avatar_id: str) -> AvatarProfile | None:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT * FROM avatar_profiles WHERE avatar_id = ?",
                (avatar_id,),
            ).fetchone()
        if row is None:
            return None
        return AvatarProfile(
            avatar_id=row["avatar_id"],
            name=row["name"],
            avatar_type=row["avatar_type"],
            asset_reference=row["asset_reference"],
            expression_set=tuple(json.loads(row["expression_set"])),
            animation_set=tuple(json.loads(row["animation_set"])),
            companion_id=row["companion_id"],
        )

    def save_profile(self, profile: AvatarProfile) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO avatar_profiles VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    profile.avatar_id,
                    profile.name,
                    profile.avatar_type,
                    profile.asset_reference,
                    json.dumps(profile.expression_set),
                    json.dumps(profile.animation_set),
                    profile.companion_id,
                ),
            )

    def get_state(self, avatar_id: str) -> AvatarState | None:
        with self._connect() as connection:
            row = self._select_state(connection, avatar_id)
        return self._to_state(row) if row is not None else None

    def save_state(self, state: AvatarState) -> None:
        with self._connect() as connection:
            self._insert_state(connection, state)

    def update_state(self, state: AvatarState) -> None:
        with self._connect() as connection:
            cursor = self._update_state(connection, state)
            if cursor.rowcount == 0:
                raise KeyError(state.avatar_id)

    def mutate_state(
        self,
        avatar_id: str,
        transition: Callable[[AvatarState | None], AvatarState],
    ) -> AvatarState:
        with self._connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            row = self._select_state(connection, avatar_id)
            current = self._to_state(row) if row is not None else None
            updated = transition(current)
            if updated.avatar_id != avatar_id:
                raise ValueError("transition must preserve avatar_id")
            if row is None:
                self._insert_state(connection, updated)
            else:
                self._update_state(connection, updated)
        return updated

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
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS avatar_profiles (
                    avatar_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    avatar_type TEXT NOT NULL,
                    asset_reference TEXT NOT NULL,
                    expression_set TEXT NOT NULL,
                    animation_set TEXT NOT NULL,
                    companion_id TEXT
                );
                CREATE TABLE IF NOT EXISTS avatar_states (
                    avatar_id TEXT PRIMARY KEY,
                    status TEXT NOT NULL,
                    expression TEXT NOT NULL,
                    action TEXT NOT NULL,
                    visibility TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                """
            )

    @staticmethod
    def _select_state(connection, avatar_id):
        return connection.execute(
            "SELECT * FROM avatar_states WHERE avatar_id = ?",
            (avatar_id,),
        ).fetchone()

    @staticmethod
    def _values(state):
        return (
            state.avatar_id,
            state.status,
            state.expression,
            state.action,
            state.visibility,
            state.updated_at.astimezone(UTC).isoformat(),
        )

    @classmethod
    def _insert_state(cls, connection, state):
        return connection.execute(
            "INSERT INTO avatar_states VALUES (?, ?, ?, ?, ?, ?)",
            cls._values(state),
        )

    @classmethod
    def _update_state(cls, connection, state):
        return connection.execute(
            """
            UPDATE avatar_states
            SET status = ?, expression = ?, action = ?, visibility = ?,
                updated_at = ? WHERE avatar_id = ?
            """,
            (
                state.status,
                state.expression,
                state.action,
                state.visibility,
                state.updated_at.astimezone(UTC).isoformat(),
                state.avatar_id,
            ),
        )

    @staticmethod
    def _to_state(row):
        return AvatarState(
            avatar_id=row["avatar_id"],
            status=row["status"],
            expression=row["expression"],
            action=row["action"],
            visibility=row["visibility"],
            updated_at=datetime.fromisoformat(row["updated_at"]).astimezone(UTC),
        )

