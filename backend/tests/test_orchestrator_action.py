import pytest

from app.core.action import (
    ActionDecision,
    ActionResolver,
)
from app.core.contracts.llm import LLMProvider
from app.core.contracts.memory import MemoryProvider
from app.core.contracts.output import OutputAdapter
from app.core.orchestrator.orchestrator import (
    ConversationOrchestrator,
)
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


class RecordingResolver(ActionResolver):
    def __init__(self) -> None:
        self.steps: list[TaskStep] = []
        self.decision = ActionDecision(
            step_id="step-1",
            tool_name="calculator",
            arguments={"expression": "2 + 2"},
        )

    def resolve(self, step: TaskStep) -> ActionDecision:
        self.steps.append(step)
        return self.decision


def make_orchestrator(
    resolver: ActionResolver | None = None,
) -> ConversationOrchestrator:
    return ConversationOrchestrator(
        memory=EmptyMemory(),
        llm=NullLLM(),
        output=NullOutput(),
        action_resolver=resolver,
    )


def make_step() -> TaskStep:
    return TaskStep(
        task_id="task-1",
        title="计算 2 + 2",
        status=TaskStepStatus.PENDING,
        order=1,
    )


def test_orchestrator_delegates_step_and_returns_decision():
    resolver = RecordingResolver()
    orchestrator = make_orchestrator(resolver)
    step = make_step()

    result = orchestrator.resolve_action(step)

    assert result is resolver.decision
    assert resolver.steps == [step]
    assert resolver.steps[0] is step


def test_orchestrator_requires_configured_action_resolver():
    orchestrator = make_orchestrator()

    with pytest.raises(
        RuntimeError,
        match="^ActionResolver is not configured$",
    ):
        orchestrator.resolve_action(make_step())
