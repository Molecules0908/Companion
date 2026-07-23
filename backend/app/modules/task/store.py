from typing import Protocol

from app.core.task.models import Task


class TaskStore(Protocol):
    """Persistence contract for immutable Task snapshots."""

    def save(self, task: Task) -> None: ...

    def get(self, task_id: str) -> Task | None: ...

    def list_by_user(self, user_id: str) -> list[Task]: ...

    def update(self, task: Task) -> None: ...

    def delete(self, task_id: str) -> None: ...
