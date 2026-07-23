from typing import Protocol

from app.core.task.models import Task
from app.core.task.execution import TaskExecution
from app.core.task.step import TaskStep


class TaskStore(Protocol):
    """Persistence contract for immutable Task snapshots."""

    def save(self, task: Task) -> None: ...

    def get(self, task_id: str) -> Task | None: ...

    def list_by_user(self, user_id: str) -> list[Task]: ...

    def update(self, task: Task) -> None: ...

    def delete(self, task_id: str) -> None: ...

    def save_step(self, step: TaskStep) -> None: ...

    def get_step(
        self,
        step_id: str,
    ) -> TaskStep | None: ...

    def get_steps(self, task_id: str) -> list[TaskStep]: ...

    def update_step(self, step: TaskStep) -> None: ...

    def delete_steps(self, task_id: str) -> None: ...

    def save_execution(
        self,
        execution: TaskExecution,
    ) -> None: ...

    def get_execution(
        self,
        execution_id: str,
    ) -> TaskExecution | None: ...

    def list_executions(
        self,
        step_id: str,
    ) -> list[TaskExecution]: ...

    def update_execution(
        self,
        execution: TaskExecution,
    ) -> None: ...

    def delete_executions(self, step_id: str) -> None: ...
