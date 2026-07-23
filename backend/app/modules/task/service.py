from dataclasses import replace
from datetime import UTC, datetime

from app.core.task.models import Task
from app.core.task.state import TaskStatus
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

    def update_step_status(
        self,
        step_id: str,
        status: TaskStepStatus,
    ) -> TaskStep:
        step = self.store.get_step(step_id)
        if step is None:
            raise KeyError(step_id)
        updated = replace(
            step,
            status=status,
            updated_at=datetime.now(UTC),
        )
        self.store.update_step(updated)
        return updated

    def delete_steps(self, task_id: str) -> None:
        self.store.delete_steps(task_id)

    def _get_required(self, task_id: str) -> Task:
        task = self.store.get(task_id)
        if task is None:
            raise KeyError(task_id)
        return task
