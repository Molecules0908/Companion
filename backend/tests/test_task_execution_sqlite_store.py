import sqlite3
from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest

from app.core.task import (
    TaskExecution,
    TaskExecutionStatus,
)
from app.modules.task.sqlite_store import SQLiteTaskStore


def make_execution(
    *,
    step_id: str = "step-1",
    created_at: datetime | None = None,
    status: TaskExecutionStatus = (
        TaskExecutionStatus.PENDING
    ),
    finished_at: datetime | None = None,
) -> TaskExecution:
    timestamp = created_at or datetime(
        2026,
        7,
        23,
        8,
        0,
        tzinfo=UTC,
    )
    return TaskExecution(
        step_id=step_id,
        status=status,
        created_at=timestamp,
        finished_at=finished_at,
    )


def test_save_and_get_execution(tmp_path):
    store = SQLiteTaskStore(tmp_path / "task.db")
    execution = make_execution()

    store.save_execution(execution)

    assert store.get_execution(
        execution.execution_id
    ) == execution


def test_get_unknown_execution_returns_none(tmp_path):
    store = SQLiteTaskStore(tmp_path / "task.db")

    assert store.get_execution("missing") is None


def test_execution_persists_across_store_instances(tmp_path):
    database_path = tmp_path / "task.db"
    finished_at = datetime(
        2026,
        7,
        23,
        9,
        0,
        tzinfo=UTC,
    )
    execution = make_execution(
        status=TaskExecutionStatus.COMPLETED,
        finished_at=finished_at,
    )
    first_store = SQLiteTaskStore(database_path)
    first_store.save_execution(execution)

    second_store = SQLiteTaskStore(database_path)

    assert second_store.get_execution(
        execution.execution_id
    ) == execution


def test_list_execution_history_is_isolated_and_oldest_first(
    tmp_path,
):
    store = SQLiteTaskStore(tmp_path / "task.db")
    created_at = datetime(2026, 7, 23, 8, 0, tzinfo=UTC)
    later = make_execution(
        created_at=created_at + timedelta(hours=1)
    )
    earlier = make_execution(created_at=created_at)
    other = make_execution(
        step_id="step-2",
        created_at=created_at - timedelta(hours=1),
    )
    for execution in (later, earlier, other):
        store.save_execution(execution)

    assert store.list_executions("step-1") == [
        earlier,
        later,
    ]


def test_duplicate_execution_save_does_not_overwrite(tmp_path):
    store = SQLiteTaskStore(tmp_path / "task.db")
    original = make_execution()
    duplicate = replace(original, result="replacement")
    store.save_execution(original)

    with pytest.raises(sqlite3.IntegrityError):
        store.save_execution(duplicate)

    assert store.get_execution(
        original.execution_id
    ) == original


def test_update_execution_preserves_created_at(tmp_path):
    store = SQLiteTaskStore(tmp_path / "task.db")
    original = make_execution()
    store.save_execution(original)
    finished_at = original.created_at + timedelta(hours=1)
    updated = replace(
        original,
        status=TaskExecutionStatus.FAILED,
        result="partial",
        error="failed",
        created_at=original.created_at + timedelta(days=1),
        finished_at=finished_at,
    )

    store.update_execution(updated)

    restored = store.get_execution(original.execution_id)
    assert restored is not None
    assert restored.status is TaskExecutionStatus.FAILED
    assert restored.result == "partial"
    assert restored.error == "failed"
    assert restored.created_at == original.created_at
    assert restored.finished_at == finished_at


def test_update_unknown_execution_raises_key_error(tmp_path):
    store = SQLiteTaskStore(tmp_path / "task.db")
    execution = make_execution()

    with pytest.raises(KeyError, match=execution.execution_id):
        store.update_execution(execution)


def test_delete_executions_removes_only_selected_step(tmp_path):
    store = SQLiteTaskStore(tmp_path / "task.db")
    selected = make_execution(step_id="step-1")
    other = make_execution(step_id="step-2")
    store.save_execution(selected)
    store.save_execution(other)

    store.delete_executions("step-1")

    assert store.list_executions("step-1") == []
    assert store.list_executions("step-2") == [other]


def test_restored_execution_times_are_utc_aware(tmp_path):
    store = SQLiteTaskStore(tmp_path / "task.db")
    finished_at = datetime(
        2026,
        7,
        23,
        9,
        0,
        tzinfo=UTC,
    )
    execution = make_execution(
        status=TaskExecutionStatus.COMPLETED,
        finished_at=finished_at,
    )
    store.save_execution(execution)

    restored = store.get_execution(execution.execution_id)

    assert restored is not None
    assert restored.created_at.tzinfo is UTC
    assert restored.finished_at is not None
    assert restored.finished_at.tzinfo is UTC
