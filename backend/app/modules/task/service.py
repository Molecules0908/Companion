from dataclasses import replace
from datetime import UTC, datetime

from app.core.task.models import Task
from app.core.task.state import TaskStatus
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

    def _get_required(self, task_id: str) -> Task:
        task = self.store.get(task_id)
        if task is None:
            raise KeyError(task_id)
        return task
