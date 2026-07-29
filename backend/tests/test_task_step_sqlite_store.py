import sqlite3
from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest

from app.core.task import TaskStep, TaskStepStatus
from app.modules.task.sqlite_store import SQLiteTaskStore


def make_step(
    *,
    task_id: str = "task-1",
    title: str = "Book travel",
    order: int = 1,
    created_at: datetime | None = None,
) -> TaskStep:
    timestamp = created_at or datetime(
        2026,
        7,
        23,
        8,
        0,
        tzinfo=UTC,
    )
    return TaskStep(
        task_id=task_id,
        title=title,
        status=TaskStepStatus.PENDING,
        order=order,
        created_at=timestamp,
        updated_at=timestamp,
    )


def test_save_and_get_step(tmp_path):
    store = SQLiteTaskStore(tmp_path / "task.db")
    step = make_step()

    store.save_step(step)

    assert store.get_step(step.step_id) == step


def test_get_unknown_step_returns_none(tmp_path):
    store = SQLiteTaskStore(tmp_path / "task.db")

    assert store.get_step("missing") is None


def test_step_persists_across_store_instances(tmp_path):
    database_path = tmp_path / "task.db"
    first_store = SQLiteTaskStore(database_path)
    step = make_step()
    first_store.save_step(step)

    second_store = SQLiteTaskStore(database_path)

    assert second_store.get_step(step.step_id) == step


def test_get_steps_filters_by_task_and_sorts_by_order(tmp_path):
    store = SQLiteTaskStore(tmp_path / "task.db")
    later = make_step(title="Later", order=2)
    earlier = make_step(title="Earlier", order=1)
    other = make_step(
        task_id="task-2",
        title="Private",
        order=0,
    )
    for step in (later, earlier, other):
        store.save_step(step)

    assert store.get_steps("task-1") == [
        earlier,
        later,
    ]


def test_duplicate_step_save_does_not_overwrite(tmp_path):
    store = SQLiteTaskStore(tmp_path / "task.db")
    original = make_step()
    duplicate = replace(original, title="Replacement")
    store.save_step(original)

    with pytest.raises(sqlite3.IntegrityError):
        store.save_step(duplicate)

    assert store.get_step(original.step_id) == original


def test_update_step_persists_status_and_preserves_created_at(
    tmp_path,
):
    store = SQLiteTaskStore(tmp_path / "task.db")
    original = make_step()
    store.save_step(original)
    updated_at = original.updated_at + timedelta(hours=1)
    updated = replace(
        original,
        title="Book train",
        status=TaskStepStatus.RUNNING,
        order=2,
        created_at=original.created_at + timedelta(days=1),
        updated_at=updated_at,
    )

    store.update_step(updated)

    restored = store.get_step(original.step_id)
    assert restored is not None
    assert restored.title == "Book train"
    assert restored.status is TaskStepStatus.RUNNING
    assert restored.order == 2
    assert restored.created_at == original.created_at
    assert restored.updated_at == updated_at


def test_update_unknown_step_raises_key_error(tmp_path):
    store = SQLiteTaskStore(tmp_path / "task.db")
    step = make_step()

    with pytest.raises(KeyError, match=step.step_id):
        store.update_step(step)


def test_delete_steps_removes_only_selected_task(tmp_path):
    store = SQLiteTaskStore(tmp_path / "task.db")
    selected = make_step(task_id="task-1")
    other = make_step(task_id="task-2")
    store.save_step(selected)
    store.save_step(other)

    store.delete_steps("task-1")

    assert store.get_steps("task-1") == []
    assert store.get_steps("task-2") == [other]


def test_restored_step_times_are_utc_aware(tmp_path):
    store = SQLiteTaskStore(tmp_path / "task.db")
    step = make_step()
    store.save_step(step)

    restored = store.get_step(step.step_id)

    assert restored is not None
    assert restored.created_at.tzinfo is UTC
    assert restored.updated_at.tzinfo is UTC
