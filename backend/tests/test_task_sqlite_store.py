import sqlite3
from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest

from app.core.task import Task, TaskStatus
from app.modules.task.sqlite_store import SQLiteTaskStore


def make_task(
    *,
    user_id: str = "user-1",
    title: str = "Plan a trip",
    status: TaskStatus = TaskStatus.PENDING,
    created_at: datetime | None = None,
) -> Task:
    timestamp = created_at or datetime(
        2026,
        7,
        23,
        8,
        0,
        tzinfo=UTC,
    )
    return Task(
        user_id=user_id,
        title=title,
        description="Create a three-day itinerary.",
        status=status,
        created_at=timestamp,
        updated_at=timestamp,
    )


def test_save_and_get_restore_task(tmp_path):
    store = SQLiteTaskStore(tmp_path / "task.db")
    task = make_task()

    store.save(task)

    assert store.get(task.task_id) == task


def test_task_persists_across_store_instances(tmp_path):
    database_path = tmp_path / "task.db"
    first_store = SQLiteTaskStore(database_path)
    task = make_task()
    first_store.save(task)

    second_store = SQLiteTaskStore(database_path)

    assert second_store.get(task.task_id) == task


def test_get_unknown_task_returns_none(tmp_path):
    store = SQLiteTaskStore(tmp_path / "task.db")

    assert store.get("missing") is None


def test_list_by_user_is_isolated_and_newest_first(tmp_path):
    store = SQLiteTaskStore(tmp_path / "task.db")
    created_at = datetime(2026, 7, 23, 8, 0, tzinfo=UTC)
    older = make_task(
        user_id="user-a",
        title="Older",
        created_at=created_at,
    )
    newer = make_task(
        user_id="user-a",
        title="Newer",
        created_at=created_at + timedelta(hours=1),
    )
    other_user = make_task(
        user_id="user-b",
        title="Private",
        created_at=created_at + timedelta(hours=2),
    )
    for task in (older, newer, other_user):
        store.save(task)

    tasks = store.list_by_user("user-a")

    assert tasks == [newer, older]
    assert other_user not in tasks


def test_update_persists_status_and_preserves_created_at(tmp_path):
    store = SQLiteTaskStore(tmp_path / "task.db")
    original = make_task()
    store.save(original)
    updated_at = original.updated_at + timedelta(hours=1)
    updated = replace(
        original,
        status=TaskStatus.RUNNING,
        created_at=original.created_at + timedelta(days=1),
        updated_at=updated_at,
    )

    store.update(updated)

    restored = store.get(original.task_id)
    assert restored is not None
    assert restored.status is TaskStatus.RUNNING
    assert restored.created_at == original.created_at
    assert restored.updated_at == updated_at


def test_update_unknown_task_raises_key_error(tmp_path):
    store = SQLiteTaskStore(tmp_path / "task.db")
    task = make_task()

    with pytest.raises(KeyError, match=task.task_id):
        store.update(task)


def test_duplicate_save_does_not_overwrite_existing_task(tmp_path):
    store = SQLiteTaskStore(tmp_path / "task.db")
    original = make_task(title="Original")
    duplicate = replace(original, title="Replacement")
    store.save(original)

    with pytest.raises(sqlite3.IntegrityError):
        store.save(duplicate)

    assert store.get(original.task_id) == original


def test_delete_removes_task(tmp_path):
    store = SQLiteTaskStore(tmp_path / "task.db")
    task = make_task()
    store.save(task)

    store.delete(task.task_id)

    assert store.get(task.task_id) is None


def test_restored_timestamps_are_utc_aware(tmp_path):
    store = SQLiteTaskStore(tmp_path / "task.db")
    task = make_task()
    store.save(task)

    restored = store.get(task.task_id)

    assert restored is not None
    assert restored.created_at.tzinfo is UTC
    assert restored.updated_at.tzinfo is UTC
