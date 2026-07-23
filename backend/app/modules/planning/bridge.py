from app.core.planning.models import PlanningDecision
from app.core.task.step import TaskStep
from app.modules.task.service import TaskService


class PlanTaskBridge:
    """Persist explicit planning steps through TaskService."""

    def __init__(self, task_service: TaskService) -> None:
        self.task_service = task_service

    def create_steps_from_plan(
        self,
        task_id: str,
        decision: PlanningDecision,
    ) -> list[TaskStep]:
        created_steps: list[TaskStep] = []
        for order, title in enumerate(
            decision.steps,
            start=1,
        ):
            created_steps.append(
                self.task_service.create_step(
                    task_id,
                    title,
                    order,
                )
            )
        return created_steps
