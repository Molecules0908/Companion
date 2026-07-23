from dataclasses import FrozenInstanceError
from datetime import UTC, datetime

import pytest

from app.core.task import (
    TaskExecution,
    TaskExecutionStatus,
)


def test_task_execution_status_has_string_values():
    assert [
        status.value
        for status in TaskExecutionStatus
    ] == [
        "PENDING",
        "RUNNING",
        "COMPLETED",
        "FAILED",
        "CANCELLED",
    ]


def test_task_execution_defaults_are_unique_and_utc_aware():
    before = datetime.now(UTC)
    first = TaskExecution(
        step_id="step-1",
        status=TaskExecutionStatus.PENDING,
    )
    second = TaskExecution(
        step_id="step-1",
        status=TaskExecutionStatus.PENDING,
    )
    after = datetime.now(UTC)

    assert first.execution_id != second.execution_id
    assert before <= first.created_at <= after
    assert first.created_at.tzinfo is UTC
    assert first.result is None
    assert first.error is None
    assert first.finished_at is None


def test_task_execution_is_frozen():
    execution = TaskExecution(
        step_id="step-1",
        status=TaskExecutionStatus.PENDING,
    )

    with pytest.raises(FrozenInstanceError):
        execution.status = TaskExecutionStatus.COMPLETED
