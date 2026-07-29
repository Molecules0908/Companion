from dataclasses import FrozenInstanceError
from datetime import UTC, datetime

import pytest

from app.core.task import Task, TaskStatus


def test_task_creation():
    task = Task(
        user_id="user-1",
        title="Hangzhou trip",
        description="Plan route, hotel, and checklist.",
        status=TaskStatus.PENDING,
    )

    assert task.user_id == "user-1"
    assert task.title == "Hangzhou trip"
    assert task.description == (
        "Plan route, hotel, and checklist."
    )
    assert task.status is TaskStatus.PENDING


def test_task_has_unique_default_id():
    first = Task(
        user_id="user-1",
        title="First",
        description="First task.",
        status=TaskStatus.PENDING,
    )
    second = Task(
        user_id="user-1",
        title="Second",
        description="Second task.",
        status=TaskStatus.PENDING,
    )

    assert first.task_id
    assert first.task_id != second.task_id


def test_task_timestamps_are_utc_aware():
    before = datetime.now(UTC)
    task = Task(
        user_id="user-1",
        title="Task",
        description="Description.",
        status=TaskStatus.PENDING,
    )
    after = datetime.now(UTC)

    assert before <= task.created_at <= after
    assert before <= task.updated_at <= after
    assert task.created_at.tzinfo is UTC
    assert task.updated_at.tzinfo is UTC


def test_task_is_frozen():
    task = Task(
        user_id="user-1",
        title="Task",
        description="Description.",
        status=TaskStatus.PENDING,
    )

    with pytest.raises(FrozenInstanceError):
        task.status = TaskStatus.COMPLETED


def test_task_status_has_string_values():
    assert [status.value for status in TaskStatus] == [
        "PENDING",
        "RUNNING",
        "COMPLETED",
        "FAILED",
        "CANCELLED",
    ]
