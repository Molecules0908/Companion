import pytest

from app.core.contracts.llm import LLMProvider
from app.core.contracts.memory import MemoryProvider
from app.core.contracts.output import OutputAdapter
from app.core.orchestrator.orchestrator import (
    ConversationOrchestrator,
)
from app.core.planning import Planner, PlanningDecision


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
    def __init__(self) -> None:
        self.goals: list[str] = []
        self.decision = PlanningDecision(
            goal="recorded",
            steps=["one"],
        )

    def plan(self, goal: str) -> PlanningDecision:
        self.goals.append(goal)
        return self.decision


def make_orchestrator(
    planner: Planner | None = None,
) -> ConversationOrchestrator:
    return ConversationOrchestrator(
        memory=EmptyMemory(),
        llm=NullLLM(),
        output=NullOutput(),
        planner=planner,
    )


def test_orchestrator_delegates_plan_to_injected_planner():
    planner = RecordingPlanner()
    orchestrator = make_orchestrator(planner)

    result = orchestrator.plan("Plan a trip")

    assert result is planner.decision
    assert planner.goals == ["Plan a trip"]


def test_orchestrator_plan_requires_configured_planner():
    orchestrator = make_orchestrator()

    with pytest.raises(
        RuntimeError,
        match="^Planner is not configured$",
    ):
        orchestrator.plan("Plan a trip")
