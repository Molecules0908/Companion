from dataclasses import FrozenInstanceError
from datetime import UTC, datetime

import pytest

from app.core.task import (
    Task,
    TaskStatus,
    TaskStep,
    TaskStepStatus,
)
from app.modules.task.service import TaskService


class FakeTaskStore:
    def __init__(self) -> None:
        self.tasks: dict[str, Task] = {}
        self.steps: dict[str, TaskStep] = {}
        self.step_calls: list[tuple[str, str]] = []

    def save(self, task: Task) -> None:
        self.tasks[task.task_id] = task

    def get(self, task_id: str) -> Task | None:
        return self.tasks.get(task_id)

    def list_by_user(self, user_id: str) -> list[Task]:
        return [
            task
            for task in self.tasks.values()
            if task.user_id == user_id
        ]

    def update(self, task: Task) -> None:
        if task.task_id not in self.tasks:
            raise KeyError(task.task_id)
        self.tasks[task.task_id] = task

    def delete(self, task_id: str) -> None:
        self.tasks.pop(task_id, None)

    def save_step(self, step: TaskStep) -> None:
        self.steps[step.step_id] = step

    def get_step(self, step_id: str) -> TaskStep | None:
        self.step_calls.append(("get_step", step_id))
        return self.steps.get(step_id)

    def get_steps(self, task_id: str) -> list[TaskStep]:
        return sorted(
            (
                step
                for step in self.steps.values()
                if step.task_id == task_id
            ),
            key=lambda step: step.order,
        )

    def update_step(self, step: TaskStep) -> None:
        self.step_calls.append(
            ("update_step", step.step_id)
        )
        if step.step_id not in self.steps:
            raise KeyError(step.step_id)
        self.steps[step.step_id] = step

    def delete_steps(self, task_id: str) -> None:
        self.steps = {
            step_id: step
            for step_id, step in self.steps.items()
            if step.task_id != task_id
        }


def make_service() -> tuple[TaskService, FakeTaskStore, Task]:
    store = FakeTaskStore()
    service = TaskService(store)
    task = service.create_task(
        "user-1",
        "Plan a trip",
        "Create an itinerary.",
    )
    return service, store, task


def test_task_step_status_has_string_values():
    assert [status.value for status in TaskStepStatus] == [
        "PENDING",
        "RUNNING",
        "COMPLETED",
        "FAILED",
        "CANCELLED",
    ]


def test_task_step_defaults_are_unique_and_utc_aware():
    before = datetime.now(UTC)
    first = TaskStep(
        task_id="task-1",
        title="Book travel",
        status=TaskStepStatus.PENDING,
        order=1,
    )
    second = TaskStep(
        task_id="task-1",
        title="Book hotel",
        status=TaskStepStatus.PENDING,
        order=2,
    )
    after = datetime.now(UTC)

    assert first.step_id != second.step_id
    assert before <= first.created_at <= after
    assert before <= first.updated_at <= after
    assert first.created_at.tzinfo is UTC
    assert first.updated_at.tzinfo is UTC


def test_task_step_is_frozen():
    step = TaskStep(
        task_id="task-1",
        title="Book travel",
        status=TaskStepStatus.PENDING,
        order=1,
    )

    with pytest.raises(FrozenInstanceError):
        step.status = TaskStepStatus.COMPLETED


def test_service_creates_and_lists_steps_in_order():
    service, _, task = make_service()
    later = service.create_step(task.task_id, "Pack", 2)
    earlier = service.create_step(task.task_id, "Book", 1)

    assert earlier.status is TaskStepStatus.PENDING
    assert service.list_steps(task.task_id) == [
        earlier,
        later,
    ]


def test_service_rejects_step_for_missing_task():
    service, _, _ = make_service()

    with pytest.raises(KeyError, match="missing"):
        service.create_step("missing", "Unknown", 1)


def test_service_gets_existing_step():
    service, _, task = make_service()
    step = service.create_step(
        task.task_id,
        "Book travel",
        1,
    )

    assert service.get_step(step.step_id) is step


def test_service_get_step_rejects_missing_id():
    service, _, _ = make_service()

    with pytest.raises(KeyError, match="missing"):
        service.get_step("missing")


def test_update_step_status_replaces_snapshot_in_order():
    service, store, task = make_service()
    original = service.create_step(
        task.task_id,
        "Book travel",
        1,
    )
    store.step_calls.clear()

    updated = service.update_step_status(
        original.step_id,
        TaskStepStatus.RUNNING,
    )

    assert updated is not original
    assert updated.status is TaskStepStatus.RUNNING
    assert updated.created_at == original.created_at
    assert updated.updated_at >= original.updated_at
    assert store.step_calls == [
        ("get_step", original.step_id),
        ("update_step", original.step_id),
    ]
    assert store.steps[original.step_id] is updated


def test_update_missing_step_raises_key_error():
    service, store, _ = make_service()

    with pytest.raises(KeyError, match="missing"):
        service.update_step_status(
            "missing",
            TaskStepStatus.RUNNING,
        )

    assert store.step_calls == [
        ("get_step", "missing")
    ]


def test_service_deletes_all_steps_for_task():
    service, _, task = make_service()
    service.create_step(task.task_id, "First", 1)
    service.create_step(task.task_id, "Second", 2)

    service.delete_steps(task.task_id)

    assert service.list_steps(task.task_id) == []
