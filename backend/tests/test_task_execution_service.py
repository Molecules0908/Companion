from datetime import UTC

import pytest

from app.core.task import (
    Task,
    TaskExecution,
    TaskExecutionStatus,
    TaskStatus,
    TaskStep,
    TaskStepStatus,
)
from app.modules.task.service import TaskService


class FakeTaskStore:
    def __init__(self) -> None:
        self.tasks: dict[str, Task] = {}
        self.steps: dict[str, TaskStep] = {}
        self.executions: dict[str, TaskExecution] = {}
        self.execution_calls: list[tuple[str, str]] = []

    def save(self, task: Task) -> None:
        self.tasks[task.task_id] = task

    def get(self, task_id: str) -> Task | None:
        return self.tasks.get(task_id)

    def list_by_user(self, user_id: str) -> list[Task]:
        return []

    def update(self, task: Task) -> None:
        self.tasks[task.task_id] = task

    def delete(self, task_id: str) -> None:
        self.tasks.pop(task_id, None)

    def save_step(self, step: TaskStep) -> None:
        self.steps[step.step_id] = step

    def get_step(self, step_id: str) -> TaskStep | None:
        return self.steps.get(step_id)

    def get_steps(self, task_id: str) -> list[TaskStep]:
        return []

    def update_step(self, step: TaskStep) -> None:
        self.steps[step.step_id] = step

    def delete_steps(self, task_id: str) -> None:
        pass

    def save_execution(
        self,
        execution: TaskExecution,
    ) -> None:
        self.executions[execution.execution_id] = execution

    def get_execution(
        self,
        execution_id: str,
    ) -> TaskExecution | None:
        self.execution_calls.append(
            ("get_execution", execution_id)
        )
        return self.executions.get(execution_id)

    def list_executions(
        self,
        step_id: str,
    ) -> list[TaskExecution]:
        return sorted(
            (
                execution
                for execution in self.executions.values()
                if execution.step_id == step_id
            ),
            key=lambda execution: execution.created_at,
        )

    def update_execution(
        self,
        execution: TaskExecution,
    ) -> None:
        self.execution_calls.append(
            ("update_execution", execution.execution_id)
        )
        if execution.execution_id not in self.executions:
            raise KeyError(execution.execution_id)
        self.executions[execution.execution_id] = execution

    def delete_executions(self, step_id: str) -> None:
        self.executions = {
            execution_id: execution
            for execution_id, execution in self.executions.items()
            if execution.step_id != step_id
        }


def make_service(
) -> tuple[TaskService, FakeTaskStore, TaskStep]:
    store = FakeTaskStore()
    service = TaskService(store)
    task = Task(
        user_id="user-1",
        title="Task",
        description="Description.",
        status=TaskStatus.PENDING,
    )
    step = TaskStep(
        task_id=task.task_id,
        title="Step",
        status=TaskStepStatus.PENDING,
        order=1,
    )
    store.save(task)
    store.save_step(step)
    return service, store, step


def test_service_creates_and_lists_pending_execution():
    service, _, step = make_service()

    execution = service.create_execution(step.step_id)

    assert execution.step_id == step.step_id
    assert execution.status is TaskExecutionStatus.PENDING
    assert execution.result is None
    assert execution.error is None
    assert execution.finished_at is None
    assert service.get_execution(execution.execution_id) is execution
    assert service.list_executions(step.step_id) == [execution]


def test_create_execution_rejects_missing_step():
    service, _, _ = make_service()

    with pytest.raises(KeyError, match="missing"):
        service.create_execution("missing")


def test_get_execution_rejects_missing_id():
    service, _, _ = make_service()

    with pytest.raises(KeyError, match="missing"):
        service.get_execution("missing")


def test_list_executions_rejects_missing_step():
    service, _, _ = make_service()

    with pytest.raises(KeyError, match="missing"):
        service.list_executions("missing")


def test_terminal_update_replaces_execution_and_finishes():
    service, store, step = make_service()
    original_step = step
    original = service.create_execution(step.step_id)
    store.execution_calls.clear()

    updated = service.update_execution_status(
        original.execution_id,
        TaskExecutionStatus.COMPLETED,
        result="done",
        error="retained error",
    )

    assert updated is not original
    assert updated.created_at == original.created_at
    assert updated.status is TaskExecutionStatus.COMPLETED
    assert updated.result == "done"
    assert updated.error == "retained error"
    assert updated.finished_at is not None
    assert updated.finished_at.tzinfo is UTC
    assert store.execution_calls == [
        ("get_execution", original.execution_id),
        ("update_execution", original.execution_id),
    ]
    assert store.steps[step.step_id] is original_step
    assert original_step.status is TaskStepStatus.PENDING


def test_non_terminal_update_has_no_finished_time():
    service, _, step = make_service()
    execution = service.create_execution(step.step_id)

    updated = service.update_execution_status(
        execution.execution_id,
        TaskExecutionStatus.RUNNING,
        result="partial",
        error="warning",
    )

    assert updated.finished_at is None
    assert updated.result == "partial"
    assert updated.error == "warning"


def test_reopening_terminal_execution_clears_finished_time():
    service, _, step = make_service()
    execution = service.create_execution(step.step_id)
    completed = service.update_execution_status(
        execution.execution_id,
        TaskExecutionStatus.FAILED,
        result="partial",
        error="failed",
    )
    assert completed.finished_at is not None

    reopened = service.update_execution_status(
        execution.execution_id,
        TaskExecutionStatus.PENDING,
        result=None,
        error="still recorded",
    )

    assert reopened.finished_at is None
    assert reopened.result is None
    assert reopened.error == "still recorded"


def test_update_missing_execution_raises_key_error():
    service, store, _ = make_service()

    with pytest.raises(KeyError, match="missing"):
        service.update_execution_status(
            "missing",
            TaskExecutionStatus.RUNNING,
        )

    assert store.execution_calls == [
        ("get_execution", "missing")
    ]
