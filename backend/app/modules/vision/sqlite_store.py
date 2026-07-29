import json
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from app.core.vision import FaceIdentity


class SQLiteFaceIdentityStore:
    """SQLite persistence for FaceIdentity snapshots."""

    def __init__(self, database_path: str | Path) -> None:
        self.database_path = Path(database_path)
        self.database_path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )
        self._create_schema()

    def save(self, identity: FaceIdentity) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO face_identities (
                    identity_id,
                    user_id,
                    embedding,
                    created_at
                )
                VALUES (?, ?, ?, ?)
                """,
                (
                    identity.identity_id,
                    identity.user_id,
                    json.dumps(list(identity.embedding)),
                    self._serialize(identity.created_at),
                ),
            )

    def get(
        self,
        identity_id: str,
    ) -> FaceIdentity | None:
        with self._connect() as connection:
            row = connection.execute(
                """
                SELECT
                    identity_id,
                    user_id,
                    embedding,
                    created_at
                FROM face_identities
                WHERE identity_id = ?
                """,
                (identity_id,),
            ).fetchone()
        return self._row_to_identity(row) if row else None

    def list_identities(self) -> list[FaceIdentity]:
        return self._list(
            """
            SELECT
                identity_id,
                user_id,
                embedding,
                created_at
            FROM face_identities
            ORDER BY created_at ASC, identity_id ASC
            """,
            (),
        )

    def list_by_user(
        self,
        user_id: str,
    ) -> list[FaceIdentity]:
        return self._list(
            """
            SELECT
                identity_id,
                user_id,
                embedding,
                created_at
            FROM face_identities
            WHERE user_id = ?
            ORDER BY created_at ASC, identity_id ASC
            """,
            (user_id,),
        )

    def _list(
        self,
        statement: str,
        parameters: tuple[str, ...],
    ) -> list[FaceIdentity]:
        with self._connect() as connection:
            rows = connection.execute(
                statement,
                parameters,
            ).fetchall()
        return [self._row_to_identity(row) for row in rows]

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
                CREATE TABLE IF NOT EXISTS face_identities (
                    identity_id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    embedding TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )

    @staticmethod
    def _serialize(value: datetime) -> str:
        return value.astimezone(UTC).isoformat()

    @staticmethod
    def _row_to_identity(row: sqlite3.Row) -> FaceIdentity:
        values: dict[str, Any] = dict(row)
        return FaceIdentity(
            identity_id=values["identity_id"],
            user_id=values["user_id"],
            embedding=tuple(
                float(value)
                for value in json.loads(values["embedding"])
            ),
            created_at=datetime.fromisoformat(
                values["created_at"]
            ).astimezone(UTC),
        )
