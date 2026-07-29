import pytest

from app.core.contracts.llm import LLMProvider
from app.core.contracts.memory import MemoryProvider
from app.core.contracts.output import OutputAdapter
from app.core.orchestrator.orchestrator import (
    ConversationOrchestrator,
)
from app.core.task import TaskProgress, TaskProgressStatus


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


class RecordingProgressService:
    def __init__(self) -> None:
        self.task_ids: list[str] = []
        self.progress = TaskProgress(
            task_id="task-1",
            total_steps=0,
            completed_steps=0,
            failed_steps=0,
            current_step_id=None,
            status=TaskProgressStatus.PENDING,
        )

    def get_progress(self, task_id: str) -> TaskProgress:
        self.task_ids.append(task_id)
        return self.progress


def make_orchestrator(
    progress_service=None,
) -> ConversationOrchestrator:
    return ConversationOrchestrator(
        memory=EmptyMemory(),
        llm=NullLLM(),
        output=NullOutput(),
        task_progress_service=progress_service,
    )


def test_orchestrator_delegates_task_progress():
    service = RecordingProgressService()
    orchestrator = make_orchestrator(service)

    result = orchestrator.get_task_progress("task-1")

    assert result is service.progress
    assert service.task_ids == ["task-1"]


def test_orchestrator_requires_progress_service():
    with pytest.raises(
        RuntimeError,
        match="^TaskProgressService is not configured$",
    ):
        make_orchestrator().get_task_progress("task-1")
