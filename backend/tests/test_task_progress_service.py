from datetime import UTC, datetime, timedelta

import pytest

from app.core.task import (
    TaskExecution,
    TaskExecutionStatus,
    TaskProgressStatus,
)
from app.modules.task.progress import TaskProgressService
from app.modules.task.service import TaskService
from app.modules.task.sqlite_store import SQLiteTaskStore


def make_service(tmp_path):
    task_service = TaskService(
        SQLiteTaskStore(tmp_path / "task.db")
    )
    task = task_service.create_task(
        "user-1",
        "Task",
        "Description.",
    )
    return task_service, task


def save_execution(
    service: TaskService,
    step_id: str,
    status: TaskExecutionStatus,
    created_at: datetime,
) -> TaskExecution:
    execution = TaskExecution(
        step_id=step_id,
        status=status,
        created_at=created_at,
    )
    service.store.save_execution(execution)
    return execution


def test_progress_for_empty_task_is_pending(tmp_path):
    service, task = make_service(tmp_path)

    progress = TaskProgressService(service).get_progress(
        task.task_id
    )

    assert progress.task_id == task.task_id
    assert progress.total_steps == 0
    assert progress.completed_steps == 0
    assert progress.failed_steps == 0
    assert progress.current_step_id is None
    assert progress.status is TaskProgressStatus.PENDING


def test_progress_for_single_completed_step(tmp_path):
    service, task = make_service(tmp_path)
    step = service.create_step(task.task_id, "Step", 1)
    save_execution(
        service,
        step.step_id,
        TaskExecutionStatus.COMPLETED,
        datetime.now(UTC),
    )

    progress = TaskProgressService(service).get_progress(
        task.task_id
    )

    assert progress.total_steps == 1
    assert progress.completed_steps == 1
    assert progress.failed_steps == 0
    assert progress.current_step_id is None
    assert progress.status is TaskProgressStatus.COMPLETED


def test_progress_reports_running_and_first_unfinished_order(
    tmp_path,
):
    service, task = make_service(tmp_path)
    third = service.create_step(task.task_id, "Third", 3)
    second = service.create_step(task.task_id, "Second", 2)
    first = service.create_step(task.task_id, "First", 1)
    now = datetime.now(UTC)
    save_execution(
        service,
        first.step_id,
        TaskExecutionStatus.COMPLETED,
        now,
    )
    save_execution(
        service,
        second.step_id,
        TaskExecutionStatus.RUNNING,
        now,
    )

    progress = TaskProgressService(service).get_progress(
        task.task_id
    )

    assert progress.total_steps == 3
    assert progress.completed_steps == 1
    assert progress.failed_steps == 0
    assert progress.current_step_id == second.step_id
    assert progress.status is TaskProgressStatus.RUNNING
    assert progress.current_step_id != third.step_id


def test_failed_latest_execution_has_priority_over_running(
    tmp_path,
):
    service, task = make_service(tmp_path)
    failed = service.create_step(task.task_id, "Failed", 1)
    running = service.create_step(task.task_id, "Running", 2)
    now = datetime.now(UTC)
    save_execution(
        service,
        failed.step_id,
        TaskExecutionStatus.FAILED,
        now,
    )
    save_execution(
        service,
        running.step_id,
        TaskExecutionStatus.RUNNING,
        now,
    )

    progress = TaskProgressService(service).get_progress(
        task.task_id
    )

    assert progress.failed_steps == 1
    assert progress.current_step_id == failed.step_id
    assert progress.status is TaskProgressStatus.FAILED


def test_progress_uses_only_latest_execution_by_created_at(
    tmp_path,
):
    service, task = make_service(tmp_path)
    step = service.create_step(task.task_id, "Retried", 1)
    now = datetime.now(UTC)
    save_execution(
        service,
        step.step_id,
        TaskExecutionStatus.COMPLETED,
        now - timedelta(minutes=1),
    )
    save_execution(
        service,
        step.step_id,
        TaskExecutionStatus.FAILED,
        now,
    )

    progress = TaskProgressService(service).get_progress(
        task.task_id
    )

    assert progress.completed_steps == 0
    assert progress.failed_steps == 1
    assert progress.current_step_id == step.step_id
    assert progress.status is TaskProgressStatus.FAILED


def test_cancelled_latest_execution_counts_as_failed(tmp_path):
    service, task = make_service(tmp_path)
    step = service.create_step(task.task_id, "Cancelled", 1)
    save_execution(
        service,
        step.step_id,
        TaskExecutionStatus.CANCELLED,
        datetime.now(UTC),
    )

    progress = TaskProgressService(service).get_progress(
        task.task_id
    )

    assert progress.failed_steps == 1
    assert progress.status is TaskProgressStatus.FAILED


def test_pending_latest_execution_remains_pending(tmp_path):
    service, task = make_service(tmp_path)
    step = service.create_step(task.task_id, "Pending", 1)
    save_execution(
        service,
        step.step_id,
        TaskExecutionStatus.PENDING,
        datetime.now(UTC),
    )

    progress = TaskProgressService(service).get_progress(
        task.task_id
    )

    assert progress.current_step_id == step.step_id
    assert progress.status is TaskProgressStatus.PENDING


def test_progress_propagates_missing_task(tmp_path):
    service = TaskService(
        SQLiteTaskStore(tmp_path / "task.db")
    )

    with pytest.raises(KeyError, match="missing"):
        TaskProgressService(service).get_progress("missing")
