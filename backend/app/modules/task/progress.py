from app.core.task.execution_state import (
    TaskExecutionStatus,
)
from app.core.task.progress import TaskProgress
from app.core.task.progress_state import (
    TaskProgressStatus,
)
from app.core.task.step import TaskStep
from app.modules.task.service import TaskService


class TaskProgressService:
    """Compute read-only Task progress from execution history."""

    def __init__(
        self,
        task_service: TaskService,
    ) -> None:
        self.task_service = task_service

    def get_progress(
        self,
        task_id: str,
    ) -> TaskProgress:
        self.task_service.get_task(task_id)
        steps = sorted(
            self.task_service.list_steps(task_id),
            key=lambda step: step.order,
        )
        observed: list[
            tuple[TaskStep, TaskProgressStatus]
        ] = [
            (
                step,
                self._get_step_status(step.step_id),
            )
            for step in steps
        ]
        completed_steps = sum(
            status is TaskProgressStatus.COMPLETED
            for _, status in observed
        )
        failed_steps = sum(
            status is TaskProgressStatus.FAILED
            for _, status in observed
        )
        current_step_id = next(
            (
                step.step_id
                for step, status in observed
                if status is not TaskProgressStatus.COMPLETED
            ),
            None,
        )

        return TaskProgress(
            task_id=task_id,
            total_steps=len(steps),
            completed_steps=completed_steps,
            failed_steps=failed_steps,
            current_step_id=current_step_id,
            status=self._get_task_status(observed),
        )

    def _get_step_status(
        self,
        step_id: str,
    ) -> TaskProgressStatus:
        executions = self.task_service.list_executions(
            step_id
        )
        if not executions:
            return TaskProgressStatus.PENDING

        latest = max(
            executions,
            key=lambda execution: execution.created_at,
        )
        return {
            TaskExecutionStatus.PENDING:
                TaskProgressStatus.PENDING,
            TaskExecutionStatus.RUNNING:
                TaskProgressStatus.RUNNING,
            TaskExecutionStatus.COMPLETED:
                TaskProgressStatus.COMPLETED,
            TaskExecutionStatus.FAILED:
                TaskProgressStatus.FAILED,
            TaskExecutionStatus.CANCELLED:
                TaskProgressStatus.FAILED,
        }[latest.status]

    @staticmethod
    def _get_task_status(
        observed: list[
            tuple[TaskStep, TaskProgressStatus]
        ],
    ) -> TaskProgressStatus:
        statuses = [
            status
            for _, status in observed
        ]
        if TaskProgressStatus.FAILED in statuses:
            return TaskProgressStatus.FAILED
        if TaskProgressStatus.RUNNING in statuses:
            return TaskProgressStatus.RUNNING
        if statuses and all(
            status is TaskProgressStatus.COMPLETED
            for status in statuses
        ):
            return TaskProgressStatus.COMPLETED
        return TaskProgressStatus.PENDING
