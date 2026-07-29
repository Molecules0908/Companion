from app.core.contracts.llm import LLMProvider
from app.core.contracts.memory import MemoryProvider
from app.core.contracts.output import OutputAdapter
from app.core.orchestrator.orchestrator import (
    ConversationOrchestrator,
)
from app.core.planning import Planner, PlanningDecision
from app.core.task import TaskStepStatus
from app.modules.planning.bridge import PlanTaskBridge
from app.modules.task.service import TaskService
from app.modules.task.sqlite_store import SQLiteTaskStore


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


class FixedPlanner(Planner):
    def __init__(self) -> None:
        self.goals: list[str] = []

    def plan(self, goal: str) -> PlanningDecision:
        self.goals.append(goal)
        return PlanningDecision(
            goal=goal,
            steps=["Research", "Book", "Pack"],
        )


def test_plan_steps_persist_through_sqlite(tmp_path):
    database_path = tmp_path / "task.db"
    service = TaskService(SQLiteTaskStore(database_path))
    task = service.create_task(
        "user-1",
        "Plan a trip",
        "Create an itinerary.",
    )
    planner = FixedPlanner()
    orchestrator = ConversationOrchestrator(
        memory=EmptyMemory(),
        llm=NullLLM(),
        output=NullOutput(),
        planner=planner,
        plan_task_bridge=PlanTaskBridge(service),
    )

    created = orchestrator.create_plan_steps(
        task.task_id,
        "Plan a trip",
    )

    assert planner.goals == ["Plan a trip"]
    assert [step.title for step in created] == [
        "Research",
        "Book",
        "Pack",
    ]
    assert [step.order for step in created] == [1, 2, 3]
    assert all(
        step.status is TaskStepStatus.PENDING
        for step in created
    )

    second_service = TaskService(
        SQLiteTaskStore(database_path)
    )
    restored = second_service.list_steps(task.task_id)
    assert restored == created
