from collections.abc import Callable, Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
import sqlite3

from app.modules.relationship.models import RelationshipState


class SQLiteRelationshipRepository:
    """Independent SQLite persistence for RelationshipState snapshots."""

    def __init__(self, database_path: str | Path) -> None:
        self.database_path = Path(database_path)
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        self._create_schema()

    def get(self, user_id: str) -> RelationshipState | None:
        with self._connect() as connection:
            row = connection.execute(
                """
                SELECT user_id, familiarity, trust, affection,
                       interaction_count, last_interaction_time,
                       created_at, updated_at
                FROM relationship_states
                WHERE user_id = ?
                """,
                (user_id,),
            ).fetchone()
        return self._to_state(row) if row is not None else None

    def save(self, state: RelationshipState) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO relationship_states (
                    user_id, familiarity, trust, affection,
                    interaction_count, last_interaction_time,
                    created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                self._values(state),
            )

    def update(self, state: RelationshipState) -> None:
        with self._connect() as connection:
            cursor = connection.execute(
                """
                UPDATE relationship_states
                SET familiarity = ?, trust = ?, affection = ?,
                    interaction_count = ?, last_interaction_time = ?,
                    updated_at = ?
                WHERE user_id = ?
                """,
                (
                    state.familiarity,
                    state.trust,
                    state.affection,
                    state.interaction_count,
                    self._serialize_optional(state.last_interaction_time),
                    self._serialize(state.updated_at),
                    state.user_id,
                ),
            )
            if cursor.rowcount == 0:
                raise KeyError(state.user_id)

    def mutate(
        self,
        user_id: str,
        transition: Callable[
            [RelationshipState | None],
            RelationshipState,
        ],
    ) -> RelationshipState:
        """Apply one state transition inside an immediate transaction."""

        with self._connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            row = connection.execute(
                """
                SELECT user_id, familiarity, trust, affection,
                       interaction_count, last_interaction_time,
                       created_at, updated_at
                FROM relationship_states
                WHERE user_id = ?
                """,
                (user_id,),
            ).fetchone()
            current = self._to_state(row) if row is not None else None
            updated = transition(current)
            if updated.user_id != user_id:
                raise ValueError("transition must preserve user_id")
            if row is None:
                connection.execute(
                    """
                    INSERT INTO relationship_states (
                        user_id, familiarity, trust, affection,
                        interaction_count, last_interaction_time,
                        created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    self._values(updated),
                )
            else:
                connection.execute(
                    """
                    UPDATE relationship_states
                    SET familiarity = ?, trust = ?, affection = ?,
                        interaction_count = ?, last_interaction_time = ?,
                        updated_at = ?
                    WHERE user_id = ?
                    """,
                    (
                        updated.familiarity,
                        updated.trust,
                        updated.affection,
                        updated.interaction_count,
                        self._serialize_optional(
                            updated.last_interaction_time
                        ),
                        self._serialize(updated.updated_at),
                        updated.user_id,
                    ),
                )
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
                CREATE TABLE IF NOT EXISTS relationship_states (
                    user_id TEXT PRIMARY KEY,
                    familiarity REAL NOT NULL,
                    trust REAL NOT NULL,
                    affection REAL NOT NULL,
                    interaction_count INTEGER NOT NULL,
                    last_interaction_time TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )

    @classmethod
    def _values(cls, state: RelationshipState) -> tuple[object, ...]:
        return (
            state.user_id,
            state.familiarity,
            state.trust,
            state.affection,
            state.interaction_count,
            cls._serialize_optional(state.last_interaction_time),
            cls._serialize(state.created_at),
            cls._serialize(state.updated_at),
        )

    @staticmethod
    def _serialize(value: datetime) -> str:
        return value.astimezone(UTC).isoformat()

    @classmethod
    def _serialize_optional(cls, value: datetime | None) -> str | None:
        return cls._serialize(value) if value is not None else None

    @staticmethod
    def _parse_optional(value: str | None) -> datetime | None:
        return datetime.fromisoformat(value).astimezone(UTC) if value else None

    @classmethod
    def _to_state(cls, row: sqlite3.Row) -> RelationshipState:
        return RelationshipState(
            user_id=row["user_id"],
            familiarity=row["familiarity"],
            trust=row["trust"],
            affection=row["affection"],
            interaction_count=row["interaction_count"],
            last_interaction_time=cls._parse_optional(
                row["last_interaction_time"]
            ),
            created_at=datetime.fromisoformat(row["created_at"]).astimezone(UTC),
            updated_at=datetime.fromisoformat(row["updated_at"]).astimezone(UTC),
        )
