from collections.abc import Callable, Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
import sqlite3

from app.modules.emotion.state import EmotionState


class SQLiteEmotionRepository:
    """Independent SQLite persistence for per-user Companion emotion."""

    def __init__(self, database_path: str | Path) -> None:
        self.database_path = Path(database_path)
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        self._create_schema()

    def get(self, user_id: str) -> EmotionState | None:
        with self._connect() as connection:
            row = self._select(connection, user_id)
        return self._to_state(row) if row is not None else None

    def save(self, state: EmotionState) -> None:
        with self._connect() as connection:
            self._insert(connection, state)

    def update(self, state: EmotionState) -> None:
        with self._connect() as connection:
            cursor = self._update(connection, state)
            if cursor.rowcount == 0:
                raise KeyError(state.user_id)

    def mutate(
        self,
        user_id: str,
        transition: Callable[[EmotionState | None], EmotionState],
    ) -> EmotionState:
        with self._connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            row = self._select(connection, user_id)
            current = self._to_state(row) if row is not None else None
            updated = transition(current)
            if updated.user_id != user_id:
                raise ValueError("transition must preserve user_id")
            if row is None:
                self._insert(connection, updated)
            else:
                self._update(connection, updated)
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
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS companion_emotion_states (
                    user_id TEXT PRIMARY KEY,
                    dominant_emotion TEXT NOT NULL,
                    valence REAL NOT NULL,
                    arousal REAL NOT NULL,
                    intensity REAL NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )

    @staticmethod
    def _select(
        connection: sqlite3.Connection,
        user_id: str,
    ) -> sqlite3.Row | None:
        return connection.execute(
            """
            SELECT user_id, dominant_emotion, valence, arousal,
                   intensity, created_at, updated_at
            FROM companion_emotion_states
            WHERE user_id = ?
            """,
            (user_id,),
        ).fetchone()

    @classmethod
    def _insert(
        cls,
        connection: sqlite3.Connection,
        state: EmotionState,
    ) -> sqlite3.Cursor:
        return connection.execute(
            """
            INSERT INTO companion_emotion_states (
                user_id, dominant_emotion, valence, arousal,
                intensity, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            cls._values(state),
        )

    @classmethod
    def _update(
        cls,
        connection: sqlite3.Connection,
        state: EmotionState,
    ) -> sqlite3.Cursor:
        return connection.execute(
            """
            UPDATE companion_emotion_states
            SET dominant_emotion = ?, valence = ?, arousal = ?,
                intensity = ?, updated_at = ?
            WHERE user_id = ?
            """,
            (
                state.dominant_emotion,
                state.valence,
                state.arousal,
                state.intensity,
                cls._serialize(state.updated_at),
                state.user_id,
            ),
        )

    @classmethod
    def _values(cls, state: EmotionState) -> tuple[object, ...]:
        return (
            state.user_id,
            state.dominant_emotion,
            state.valence,
            state.arousal,
            state.intensity,
            cls._serialize(state.created_at),
            cls._serialize(state.updated_at),
        )

    @staticmethod
    def _serialize(value: datetime) -> str:
        return value.astimezone(UTC).isoformat()

    @staticmethod
    def _to_state(row: sqlite3.Row) -> EmotionState:
        return EmotionState(
            user_id=row["user_id"],
            dominant_emotion=row["dominant_emotion"],
            valence=row["valence"],
            arousal=row["arousal"],
            intensity=row["intensity"],
            created_at=datetime.fromisoformat(row["created_at"]).astimezone(UTC),
            updated_at=datetime.fromisoformat(row["updated_at"]).astimezone(UTC),
        )
