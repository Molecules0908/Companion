from dataclasses import replace
from datetime import UTC, datetime

from app.core.task.models import Task
from app.core.task.state import TaskStatus
from app.core.task.execution import TaskExecution
from app.core.task.execution_state import TaskExecutionStatus
from app.core.task.step import TaskStep
from app.core.task.step_state import TaskStepStatus
from app.modules.task.store import TaskStore


class TaskService:
    """Business operations for tracked user tasks."""

    def __init__(self, store: TaskStore) -> None:
        self.store = store

    def create_task(
        self,
        user_id: str,
        title: str,
        description: str,
    ) -> Task:
        task = Task(
            user_id=user_id,
            title=title,
            description=description,
            status=TaskStatus.PENDING,
        )
        self.store.save(task)
        return task

    def get_task(self, task_id: str) -> Task:
        return self._get_required(task_id)

    def update_status(
        self,
        task_id: str,
        status: TaskStatus,
    ) -> Task:
        task = self._get_required(task_id)
        updated = replace(
            task,
            status=status,
            updated_at=datetime.now(UTC),
        )
        self.store.update(updated)
        return updated

    def list_tasks(self, user_id: str) -> list[Task]:
        return self.store.list_by_user(user_id)

    def delete_task(self, task_id: str) -> None:
        self.store.delete(task_id)

    def create_step(
        self,
        task_id: str,
        title: str,
        order: int,
    ) -> TaskStep:
        self._get_required(task_id)
        step = TaskStep(
            task_id=task_id,
            title=title,
            status=TaskStepStatus.PENDING,
            order=order,
        )
        self.store.save_step(step)
        return step

    def list_steps(self, task_id: str) -> list[TaskStep]:
        self._get_required(task_id)
        return self.store.get_steps(task_id)

    def get_step(self, step_id: str) -> TaskStep:
        step = self.store.get_step(step_id)
        if step is None:
            raise KeyError(step_id)
        return step

    def update_step_status(
        self,
        step_id: str,
        status: TaskStepStatus,
    ) -> TaskStep:
        step = self.get_step(step_id)
        updated = replace(
            step,
            status=status,
            updated_at=datetime.now(UTC),
        )
        self.store.update_step(updated)
        return updated

    def delete_steps(self, task_id: str) -> None:
        self.store.delete_steps(task_id)

    def create_execution(
        self,
        step_id: str,
    ) -> TaskExecution:
        if self.store.get_step(step_id) is None:
            raise KeyError(step_id)
        execution = TaskExecution(
            step_id=step_id,
            status=TaskExecutionStatus.PENDING,
        )
        self.store.save_execution(execution)
        return execution

    def get_execution(
        self,
        execution_id: str,
    ) -> TaskExecution:
        execution = self.store.get_execution(execution_id)
        if execution is None:
            raise KeyError(execution_id)
        return execution

    def list_executions(
        self,
        step_id: str,
    ) -> list[TaskExecution]:
        if self.store.get_step(step_id) is None:
            raise KeyError(step_id)
        return self.store.list_executions(step_id)

    def update_execution_status(
        self,
        execution_id: str,
        status: TaskExecutionStatus,
        result: str | None = None,
        error: str | None = None,
    ) -> TaskExecution:
        execution = self.get_execution(execution_id)
        terminal_statuses = {
            TaskExecutionStatus.COMPLETED,
            TaskExecutionStatus.FAILED,
            TaskExecutionStatus.CANCELLED,
        }
        finished_at = (
            datetime.now(UTC)
            if status in terminal_statuses
            else None
        )
        updated = replace(
            execution,
            status=status,
            result=result,
            error=error,
            finished_at=finished_at,
        )
        self.store.update_execution(updated)
        return updated

    def _get_required(self, task_id: str) -> Task:
        task = self.store.get(task_id)
        if task is None:
            raise KeyError(task_id)
        return task
