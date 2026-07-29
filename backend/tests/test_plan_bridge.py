from copy import deepcopy

import pytest

from app.core.planning import PlanningDecision
from app.core.task import TaskStep, TaskStepStatus
from app.modules.planning.bridge import PlanTaskBridge


class RecordingTaskService:
    def __init__(
        self,
        *,
        fail_at: int | None = None,
        error: Exception | None = None,
    ) -> None:
        self.fail_at = fail_at
        self.error = error
        self.calls: list[tuple[str, str, int]] = []
        self.created: list[TaskStep] = []

    def create_step(
        self,
        task_id: str,
        title: str,
        order: int,
    ) -> TaskStep:
        self.calls.append((task_id, title, order))
        if len(self.calls) == self.fail_at:
            assert self.error is not None
            raise self.error
        step = TaskStep(
            task_id=task_id,
            title=title,
            status=TaskStepStatus.PENDING,
            order=order,
        )
        self.created.append(step)
        return step


def test_bridge_converts_steps_in_order_and_returns_created_values():
    service = RecordingTaskService()
    bridge = PlanTaskBridge(service)
    decision = PlanningDecision(
        goal="Plan a trip",
        steps=["Book", "", "Book"],
    )
    before = deepcopy(decision)

    result = bridge.create_steps_from_plan(
        "task-1",
        decision,
    )

    assert service.calls == [
        ("task-1", "Book", 1),
        ("task-1", "", 2),
        ("task-1", "Book", 3),
    ]
    assert result == service.created
    assert [step.order for step in result] == [1, 2, 3]
    assert len({step.step_id for step in result}) == 3
    assert all(
        step.status is TaskStepStatus.PENDING
        for step in result
    )
    assert decision == before
    assert decision.steps == ["Book", "", "Book"]


def test_empty_plan_returns_empty_without_service_call():
    service = RecordingTaskService()
    bridge = PlanTaskBridge(service)
    decision = PlanningDecision(
        goal="Nothing to split",
        steps=[],
    )

    first = bridge.create_steps_from_plan(
        "task-1",
        decision,
    )
    second = bridge.create_steps_from_plan(
        "task-1",
        decision,
    )

    assert first == []
    assert second == []
    assert first is not second
    assert service.calls == []


def test_bridge_propagates_failure_and_keeps_prior_steps():
    error = RuntimeError("second step failed")
    service = RecordingTaskService(
        fail_at=2,
        error=error,
    )
    bridge = PlanTaskBridge(service)
    decision = PlanningDecision(
        goal="Plan",
        steps=["First", "Second", "Third"],
    )

    with pytest.raises(RuntimeError) as exc_info:
        bridge.create_steps_from_plan("task-1", decision)

    assert exc_info.value is error
    assert service.calls == [
        ("task-1", "First", 1),
        ("task-1", "Second", 2),
    ]
    assert [step.title for step in service.created] == [
        "First"
    ]
