import pytest

from app.core.contracts.llm import LLMProvider
from app.core.contracts.memory import MemoryProvider
from app.core.contracts.output import OutputAdapter
from app.core.orchestrator.orchestrator import (
    ConversationOrchestrator,
)
from app.core.planning import Planner, PlanningDecision
from app.core.task import TaskStep, TaskStepStatus


class EmptyMemory(MemoryProvider):
    async def retrieve(
        self,
        user_id: str,
        query: str,
    ) -> list[str]:
        return []


class NullLLM(LLMProvider):
    async def generate(self, prompt: str) -> str:
        return "unused"


class NullOutput(OutputAdapter):
    async def send(self, content: str) -> None:
        pass


class RecordingPlanner(Planner):
    def __init__(
        self,
        calls: list[str],
    ) -> None:
        self.calls = calls
        self.decision = PlanningDecision(
            goal="recorded goal",
            steps=["First"],
        )

    def plan(self, goal: str) -> PlanningDecision:
        self.calls.append(f"plan:{goal}")
        return self.decision


class RecordingBridge:
    def __init__(
        self,
        calls: list[str],
    ) -> None:
        self.calls = calls
        self.arguments = None
        self.steps = [
            TaskStep(
                task_id="task-1",
                title="First",
                status=TaskStepStatus.PENDING,
                order=1,
            )
        ]

    def create_steps_from_plan(
        self,
        task_id: str,
        decision: PlanningDecision,
    ) -> list[TaskStep]:
        self.calls.append(f"bridge:{task_id}")
        self.arguments = (task_id, decision)
        return self.steps


def make_orchestrator(
    *,
    planner=None,
    bridge=None,
) -> ConversationOrchestrator:
    return ConversationOrchestrator(
        memory=EmptyMemory(),
        llm=NullLLM(),
        output=NullOutput(),
        planner=planner,
        plan_task_bridge=bridge,
    )


def test_create_plan_steps_plans_then_delegates_exact_values():
    calls: list[str] = []
    planner = RecordingPlanner(calls)
    bridge = RecordingBridge(calls)
    orchestrator = make_orchestrator(
        planner=planner,
        bridge=bridge,
    )

    result = orchestrator.create_plan_steps(
        "task-1",
        "Plan a trip",
    )

    assert result is bridge.steps
    assert calls == [
        "plan:Plan a trip",
        "bridge:task-1",
    ]
    assert bridge.arguments == (
        "task-1",
        planner.decision,
    )


def test_create_plan_steps_checks_planner_before_bridge():
    orchestrator = make_orchestrator()

    with pytest.raises(
        RuntimeError,
        match="^Planner is not configured$",
    ):
        orchestrator.create_plan_steps(
            "task-1",
            "Plan a trip",
        )


def test_create_plan_steps_requires_bridge_after_planning():
    calls: list[str] = []
    planner = RecordingPlanner(calls)
    orchestrator = make_orchestrator(planner=planner)

    with pytest.raises(
        RuntimeError,
        match="^PlanTaskBridge is not configured$",
    ):
        orchestrator.create_plan_steps(
            "task-1",
            "Plan a trip",
        )

    assert calls == ["plan:Plan a trip"]
