from dataclasses import FrozenInstanceError
from datetime import UTC

import pytest

from app.core.task import (
    TaskProgress,
    TaskProgressStatus,
)


def test_task_progress_defaults_to_utc_created_at():
    progress = TaskProgress(
        task_id="task-1",
        total_steps=0,
        completed_steps=0,
        failed_steps=0,
        current_step_id=None,
        status=TaskProgressStatus.PENDING,
    )

    assert progress.created_at.tzinfo is UTC
    assert progress.task_id == "task-1"
    assert progress.total_steps == 0
    assert progress.completed_steps == 0
    assert progress.failed_steps == 0
    assert progress.current_step_id is None


def test_task_progress_is_frozen():
    progress = TaskProgress(
        task_id="task-1",
        total_steps=1,
        completed_steps=0,
        failed_steps=0,
        current_step_id="step-1",
        status=TaskProgressStatus.RUNNING,
    )

    with pytest.raises(FrozenInstanceError):
        progress.status = TaskProgressStatus.COMPLETED


def test_task_progress_status_values_are_strings():
    assert [status.value for status in TaskProgressStatus] == [
        "PENDING",
        "RUNNING",
        "COMPLETED",
        "FAILED",
    ]
