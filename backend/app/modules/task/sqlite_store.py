import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from app.core.task.models import Task
from app.core.task.state import TaskStatus
from app.core.task.execution import TaskExecution
from app.core.task.execution_state import TaskExecutionStatus
from app.core.task.step import TaskStep
from app.core.task.step_state import TaskStepStatus


class SQLiteTaskStore:
    """SQLite persistence for immutable Task snapshots."""

    def __init__(self, database_path: str | Path) -> None:
        self.database_path = Path(database_path)
        self.database_path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )
        self._create_schema()

    def save(self, task: Task) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO tasks (
                    task_id,
                    user_id,
                    title,
                    description,
                    status,
                    created_at,
                    updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                self._task_values(task),
            )

    def get(self, task_id: str) -> Task | None:
        with self._connect() as connection:
            row = connection.execute(
                """
                SELECT
                    task_id,
                    user_id,
                    title,
                    description,
                    status,
                    created_at,
                    updated_at
                FROM tasks
                WHERE task_id = ?
                """,
                (task_id,),
            ).fetchone()

        return self._row_to_task(row) if row is not None else None

    def list_by_user(self, user_id: str) -> list[Task]:
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT
                    task_id,
                    user_id,
                    title,
                    description,
                    status,
                    created_at,
                    updated_at
                FROM tasks
                WHERE user_id = ?
                ORDER BY created_at DESC
                """,
                (user_id,),
            ).fetchall()

        return [self._row_to_task(row) for row in rows]

    def update(self, task: Task) -> None:
        with self._connect() as connection:
            cursor = connection.execute(
                """
                UPDATE tasks
                SET
                    user_id = ?,
                    title = ?,
                    description = ?,
                    status = ?,
                    updated_at = ?
                WHERE task_id = ?
                """,
                (
                    task.user_id,
                    task.title,
                    task.description,
                    task.status.value,
                    self._serialize_datetime(task.updated_at),
                    task.task_id,
                ),
            )
            if cursor.rowcount == 0:
                raise KeyError(task.task_id)

    def delete(self, task_id: str) -> None:
        with self._connect() as connection:
            connection.execute(
                "DELETE FROM tasks WHERE task_id = ?",
                (task_id,),
            )

    def save_step(self, step: TaskStep) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO task_steps (
                    step_id,
                    task_id,
                    title,
                    status,
                    step_order,
                    created_at,
                    updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                self._step_values(step),
            )

    def get_step(self, step_id: str) -> TaskStep | None:
        with self._connect() as connection:
            row = connection.execute(
                """
                SELECT
                    step_id,
                    task_id,
                    title,
                    status,
                    step_order,
                    created_at,
                    updated_at
                FROM task_steps
                WHERE step_id = ?
                """,
                (step_id,),
            ).fetchone()

        return (
            self._row_to_step(row)
            if row is not None
            else None
        )

    def get_steps(self, task_id: str) -> list[TaskStep]:
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT
                    step_id,
                    task_id,
                    title,
                    status,
                    step_order,
                    created_at,
                    updated_at
                FROM task_steps
                WHERE task_id = ?
                ORDER BY step_order ASC
                """,
                (task_id,),
            ).fetchall()

        return [self._row_to_step(row) for row in rows]

    def update_step(self, step: TaskStep) -> None:
        with self._connect() as connection:
            cursor = connection.execute(
                """
                UPDATE task_steps
                SET
                    task_id = ?,
                    title = ?,
                    status = ?,
                    step_order = ?,
                    updated_at = ?
                WHERE step_id = ?
                """,
                (
                    step.task_id,
                    step.title,
                    step.status.value,
                    step.order,
                    self._serialize_datetime(step.updated_at),
                    step.step_id,
                ),
            )
            if cursor.rowcount == 0:
                raise KeyError(step.step_id)

    def delete_steps(self, task_id: str) -> None:
        with self._connect() as connection:
            connection.execute(
                "DELETE FROM task_steps WHERE task_id = ?",
                (task_id,),
            )

    def save_execution(
        self,
        execution: TaskExecution,
    ) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO task_executions (
                    execution_id,
                    step_id,
                    status,
                    result,
                    error,
                    created_at,
                    finished_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                self._execution_values(execution),
            )

    def get_execution(
        self,
        execution_id: str,
    ) -> TaskExecution | None:
        with self._connect() as connection:
            row = connection.execute(
                """
                SELECT
                    execution_id,
                    step_id,
                    status,
                    result,
                    error,
                    created_at,
                    finished_at
                FROM task_executions
                WHERE execution_id = ?
                """,
                (execution_id,),
            ).fetchone()

        return (
            self._row_to_execution(row)
            if row is not None
            else None
        )

    def list_executions(
        self,
        step_id: str,
    ) -> list[TaskExecution]:
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT
                    execution_id,
                    step_id,
                    status,
                    result,
                    error,
                    created_at,
                    finished_at
                FROM task_executions
                WHERE step_id = ?
                ORDER BY created_at ASC
                """,
                (step_id,),
            ).fetchall()

        return [
            self._row_to_execution(row)
            for row in rows
        ]

    def update_execution(
        self,
        execution: TaskExecution,
    ) -> None:
        with self._connect() as connection:
            cursor = connection.execute(
                """
                UPDATE task_executions
                SET
                    step_id = ?,
                    status = ?,
                    result = ?,
                    error = ?,
                    finished_at = ?
                WHERE execution_id = ?
                """,
                (
                    execution.step_id,
                    execution.status.value,
                    execution.result,
                    execution.error,
                    self._serialize_optional_datetime(
                        execution.finished_at
                    ),
                    execution.execution_id,
                ),
            )
            if cursor.rowcount == 0:
                raise KeyError(execution.execution_id)

    def delete_executions(self, step_id: str) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                DELETE FROM task_executions
                WHERE step_id = ?
                """,
                (step_id,),
            )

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
                CREATE TABLE IF NOT EXISTS tasks (
                    task_id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    title TEXT NOT NULL,
                    description TEXT NOT NULL,
                    status TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS task_steps (
                    step_id TEXT PRIMARY KEY,
                    task_id TEXT NOT NULL,
                    title TEXT NOT NULL,
                    status TEXT NOT NULL,
                    step_order INTEGER NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS task_executions (
                    execution_id TEXT PRIMARY KEY,
                    step_id TEXT NOT NULL,
                    status TEXT NOT NULL,
                    result TEXT,
                    error TEXT,
                    created_at TEXT NOT NULL,
                    finished_at TEXT
                )
                """
            )

    @classmethod
    def _task_values(cls, task: Task) -> tuple[str, ...]:
        return (
            task.task_id,
            task.user_id,
            task.title,
            task.description,
            task.status.value,
            cls._serialize_datetime(task.created_at),
            cls._serialize_datetime(task.updated_at),
        )

    @classmethod
    def _step_values(
        cls,
        step: TaskStep,
    ) -> tuple[str | int, ...]:
        return (
            step.step_id,
            step.task_id,
            step.title,
            step.status.value,
            step.order,
            cls._serialize_datetime(step.created_at),
            cls._serialize_datetime(step.updated_at),
        )

    @classmethod
    def _execution_values(
        cls,
        execution: TaskExecution,
    ) -> tuple[str | None, ...]:
        return (
            execution.execution_id,
            execution.step_id,
            execution.status.value,
            execution.result,
            execution.error,
            cls._serialize_datetime(execution.created_at),
            cls._serialize_optional_datetime(
                execution.finished_at
            ),
        )

    @staticmethod
    def _serialize_datetime(value: datetime) -> str:
        return value.astimezone(UTC).isoformat()

    @classmethod
    def _serialize_optional_datetime(
        cls,
        value: datetime | None,
    ) -> str | None:
        if value is None:
            return None
        return cls._serialize_datetime(value)

    @staticmethod
    def _row_to_task(row: sqlite3.Row) -> Task:
        values: dict[str, Any] = dict(row)
        return Task(
            task_id=values["task_id"],
            user_id=values["user_id"],
            title=values["title"],
            description=values["description"],
            status=TaskStatus(values["status"]),
            created_at=datetime.fromisoformat(
                values["created_at"]
            ).astimezone(UTC),
            updated_at=datetime.fromisoformat(
                values["updated_at"]
            ).astimezone(UTC),
        )

    @staticmethod
    def _row_to_step(row: sqlite3.Row) -> TaskStep:
        values: dict[str, Any] = dict(row)
        return TaskStep(
            step_id=values["step_id"],
            task_id=values["task_id"],
            title=values["title"],
            status=TaskStepStatus(values["status"]),
            order=values["step_order"],
            created_at=datetime.fromisoformat(
                values["created_at"]
            ).astimezone(UTC),
            updated_at=datetime.fromisoformat(
                values["updated_at"]
            ).astimezone(UTC),
        )

    @staticmethod
    def _row_to_execution(
        row: sqlite3.Row,
    ) -> TaskExecution:
        values: dict[str, Any] = dict(row)
        finished_at = values["finished_at"]
        return TaskExecution(
            execution_id=values["execution_id"],
            step_id=values["step_id"],
            status=TaskExecutionStatus(values["status"]),
            result=values["result"],
            error=values["error"],
            created_at=datetime.fromisoformat(
                values["created_at"]
            ).astimezone(UTC),
            finished_at=(
                datetime.fromisoformat(
                    finished_at
                ).astimezone(UTC)
                if finished_at is not None
                else None
            ),
        )
