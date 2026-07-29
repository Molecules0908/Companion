import asyncio

from app.core.agent import (
    AgentContext,
    AgentState,
    FinalAnswer,
    ToolResult,
)
from app.core.companion import CompanionProfile
from app.core.companion.execution_context import (
    CompanionExecutionContext,
    bind_companion_execution_context,
    reset_companion_execution_context,
)
from app.core.contracts.memory import MemoryProvider
from app.core.llm import LLMResponse
from app.core.orchestrator.orchestrator import ConversationOrchestrator
from app.core.task import Task, TaskStatus
from app.core.tools.definition import ToolDefinition
from app.modules.agent import AgentBrain
from app.modules.llm import LLMService


class RecordingMemory(MemoryProvider):
    async def retrieve(
        self,
        user_id: str,
        query: str,
    ) -> list[str]:
        return ["remembered preference"]


class RecordingLegacyLLM:
    def __init__(self):
        self.prompts: list[str] = []

    async def generate(self, prompt: str) -> str:
        self.prompts.append(prompt)
        return "legacy response"


class NullOutput:
    async def send(self, content: str) -> None:
        return None


class RecordingNewProvider:
    def __init__(self):
        self.prompts: list[str] = []

    async def generate(self, prompt: str) -> LLMResponse:
        self.prompts.append(prompt)
        return LLMResponse(
            content="brain response",
            provider="fake",
        )


class FakeTaskService:
    def list_tasks(self, user_id: str) -> list[Task]:
        return [
            Task(
                user_id=user_id,
                title="Current task",
                description="Observe task context.",
                status=TaskStatus.RUNNING,
            )
        ]


def make_state() -> AgentState:
    state = AgentState(
        user_id="user-1",
        conversation_id="conversation-1",
        user_message="Current message",
    )
    state.tool_results.append(
        ToolResult(
            call_id="call-1",
            tool_name="calculator",
            result=4,
        )
    )
    return state


def test_orchestrator_uses_complete_new_agent_brain_chain():
    legacy_llm = RecordingLegacyLLM()
    new_provider = RecordingNewProvider()
    brain = AgentBrain(LLMService(new_provider))
    orchestrator = ConversationOrchestrator(
        memory=RecordingMemory(),
        llm=legacy_llm,
        output=NullOutput(),
        tool_definitions=lambda: [
            ToolDefinition(
                name="calculator",
                description="Calculate.",
                parameters={},
            )
        ],
        task_service=FakeTaskService(),
        agent_brain=brain,
    )
    token = bind_companion_execution_context(
        CompanionExecutionContext(
            profile=CompanionProfile(
                name="Nova",
                personality="patient",
                speaking_style="warm",
            )
        )
    )
    try:
        decision = asyncio.run(orchestrator.reason(make_state()))
    finally:
        reset_companion_execution_context(token)

    assert decision == FinalAnswer(response="brain response")
    assert legacy_llm.prompts == []
    prompt = new_provider.prompts[0]
    assert "Name: Nova" in prompt
    assert "remembered preference" in prompt
    assert "Current message" in prompt
    assert "conversation-1" in prompt
    assert '"name": "calculator"' in prompt
    assert "call-1" in prompt
    assert '"title": "Current task"' in prompt


def test_orchestrator_passes_collected_agent_context_to_brain():
    captured: list[AgentContext] = []

    class RecordingBrain:
        async def reason(
            self,
            context: AgentContext,
        ) -> FinalAnswer:
            captured.append(context)
            return FinalAnswer(response="captured")

    orchestrator = ConversationOrchestrator(
        memory=RecordingMemory(),
        llm=RecordingLegacyLLM(),
        output=NullOutput(),
        agent_brain=RecordingBrain(),
    )

    result = asyncio.run(orchestrator.reason(make_state()))

    assert result == FinalAnswer(response="captured")
    assert len(captured) == 1
    assert captured[0].user_id == "user-1"
    assert captured[0].conversation_id == "conversation-1"
    assert captured[0].message == "Current message"
    assert captured[0].memories == ["remembered preference"]


def test_orchestrator_without_brain_keeps_legacy_reasoning_path():
    legacy_llm = RecordingLegacyLLM()
    orchestrator = ConversationOrchestrator(
        memory=RecordingMemory(),
        llm=legacy_llm,
        output=NullOutput(),
    )

    decision = asyncio.run(orchestrator.reason(make_state()))

    assert decision == FinalAnswer(response="legacy response")
    assert len(legacy_llm.prompts) == 1
    assert "Current message" in legacy_llm.prompts[0]
