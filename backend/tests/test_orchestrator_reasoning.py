import json

import pytest

from app.core.agent import (
    AgentState,
    FinalAnswer,
    ToolCall,
    ToolResult,
)
from app.core.agent.context import AgentContext
from app.core.context.conversation_context import ConversationContext
from app.core.contracts.llm import LLMProvider
from app.core.contracts.memory import MemoryProvider
from app.core.contracts.output import OutputAdapter
from app.core.orchestrator.orchestrator import (
    ConversationOrchestrator,
)
from app.core.tools.definition import ToolDefinition
from app.core.task import Task, TaskStatus


class FakeMemory(MemoryProvider):
    def __init__(self) -> None:
        self.calls: list[tuple[str, str]] = []

    async def retrieve(
        self,
        user_id: str,
        query: str,
    ) -> list[str]:
        self.calls.append((user_id, query))
        return ["remembered context"]


class FakeLLM(LLMProvider):
    def __init__(self, response: str | Exception) -> None:
        self.response = response
        self.prompts: list[str] = []

    async def generate(
        self,
        prompt: str,
    ) -> str:
        self.prompts.append(prompt)
        if isinstance(self.response, Exception):
            raise self.response
        return self.response


class FakeOutput(OutputAdapter):
    def __init__(self) -> None:
        self.messages: list[str] = []

    async def send(
        self,
        content: str,
    ) -> None:
        self.messages.append(content)


def make_state() -> AgentState:
    return AgentState(
        user_id="user-1",
        conversation_id="conversation-1",
        user_message="What is 2 + 2?",
    )


def make_orchestrator(
    llm: LLMProvider,
    memory: MemoryProvider | None = None,
    tool_definitions=None,
    task_service=None,
) -> ConversationOrchestrator:
    return ConversationOrchestrator(
        memory=memory or FakeMemory(),
        llm=llm,
        output=FakeOutput(),
        tool_definitions=tool_definitions,
        task_service=task_service,
    )


@pytest.mark.anyio
async def test_reason_returns_final_answer_for_text_output():
    orchestrator = make_orchestrator(
        FakeLLM("The result is 4.")
    )

    decision = await orchestrator.reason(make_state())

    assert decision == FinalAnswer(
        response="The result is 4."
    )


@pytest.mark.anyio
async def test_reason_returns_tool_call_for_tool_json():
    output = json.dumps(
        {
            "call_id": "call-1",
            "tool_name": "calculator",
            "arguments": {"expression": "2 + 2"},
        }
    )
    orchestrator = make_orchestrator(FakeLLM(output))

    decision = await orchestrator.reason(make_state())

    assert decision == ToolCall(
        call_id="call-1",
        tool_name="calculator",
        arguments={"expression": "2 + 2"},
    )


@pytest.mark.anyio
async def test_reason_passes_agent_state_and_memory_to_llm():
    llm = FakeLLM("Done")
    memory = FakeMemory()
    orchestrator = make_orchestrator(llm, memory)
    state = make_state()
    state.current_step = 2
    state.tool_calls.append(
        ToolCall(
            call_id="call-1",
            tool_name="calculator",
            arguments={"expression": "2 + 2"},
        )
    )
    state.tool_results.append(
        ToolResult(
            call_id="call-1",
            tool_name="calculator",
            result=4,
        )
    )

    await orchestrator.reason(state)

    assert memory.calls == [
        ("user-1", "What is 2 + 2?")
    ]
    prompt = llm.prompts[0]
    assert "user-1" in prompt
    assert "conversation-1" in prompt
    assert "What is 2 + 2?" in prompt
    assert "remembered context" in prompt
    assert "call-1" in prompt
    assert "calculator" in prompt
    assert "2 + 2" in prompt
    assert "4" in prompt


@pytest.mark.anyio
async def test_reason_propagates_llm_exception():
    error = RuntimeError("llm failed")
    orchestrator = make_orchestrator(FakeLLM(error))

    with pytest.raises(RuntimeError) as exc_info:
        await orchestrator.reason(make_state())

    assert exc_info.value is error


@pytest.mark.anyio
async def test_reason_includes_explicit_empty_tool_list():
    llm = FakeLLM("Done")
    orchestrator = make_orchestrator(
        llm,
        tool_definitions=lambda: [],
    )

    await orchestrator.reason(make_state())

    assert "Available Tools:\n[]" in llm.prompts[0]
    assert "No tools are currently available." in llm.prompts[0]


@pytest.mark.anyio
async def test_reason_includes_tool_definition_in_prompt():
    definition = ToolDefinition(
        name="calculator",
        description="Calculate an expression.",
        parameters={
            "type": "object",
            "properties": {
                "expression": {"type": "string"},
            },
            "required": ["expression"],
        },
    )
    llm = FakeLLM("Done")
    orchestrator = make_orchestrator(
        llm,
        tool_definitions=lambda: [definition],
    )

    await orchestrator.reason(make_state())

    expected = json.dumps(
        [
            {
                "name": definition.name,
                "description": definition.description,
                "parameters": definition.parameters,
            }
        ],
        ensure_ascii=False,
        indent=2,
        sort_keys=True,
    )
    assert f"Available Tools:\n{expected}" in llm.prompts[0]


@pytest.mark.anyio
async def test_reason_preserves_definition_source_order():
    definitions = [
        ToolDefinition(
            name="calculator",
            description="Calculate.",
            parameters={},
        ),
        ToolDefinition(
            name="search",
            description="Search.",
            parameters={},
        ),
    ]
    llm = FakeLLM("Done")
    orchestrator = make_orchestrator(
        llm,
        tool_definitions=lambda: definitions,
    )

    await orchestrator.reason(make_state())

    prompt = llm.prompts[0]
    assert prompt.index('"name": "calculator"') < prompt.index(
        '"name": "search"'
    )


@pytest.mark.anyio
async def test_reason_reads_tool_definitions_on_every_call():
    calls = 0

    def list_definitions() -> list[ToolDefinition]:
        nonlocal calls
        calls += 1
        return []

    orchestrator = make_orchestrator(
        FakeLLM("Done"),
        tool_definitions=list_definitions,
    )

    await orchestrator.reason(make_state())
    await orchestrator.reason(make_state())

    assert calls == 2


@pytest.mark.anyio
async def test_reason_propagates_definition_source_exception():
    error = RuntimeError("discovery failed")

    def fail() -> list[ToolDefinition]:
        raise error

    orchestrator = make_orchestrator(
        FakeLLM("unused"),
        tool_definitions=fail,
    )

    with pytest.raises(RuntimeError) as exc_info:
        await orchestrator.reason(make_state())

    assert exc_info.value is error


@pytest.mark.anyio
async def test_reason_propagates_tool_definition_serialization_error():
    definition = ToolDefinition(
        name="invalid",
        description="Invalid metadata.",
        parameters={"value": object()},
    )
    orchestrator = make_orchestrator(
        FakeLLM("unused"),
        tool_definitions=lambda: [definition],
    )

    with pytest.raises(TypeError):
        await orchestrator.reason(make_state())


@pytest.mark.anyio
async def test_handle_does_not_read_tool_definitions():
    calls = 0

    def list_definitions() -> list[ToolDefinition]:
        nonlocal calls
        calls += 1
        return []

    orchestrator = make_orchestrator(
        FakeLLM("ordinary response"),
        tool_definitions=list_definitions,
    )

    result = await orchestrator.handle(
        ConversationContext(
            user_id="user-1",
            message="Hello",
        )
    )

    assert result == "ordinary response"
    assert calls == 0


@pytest.mark.anyio
async def test_reason_builds_agent_context(monkeypatch):
    captured: list[AgentContext] = []

    def format_context(context: AgentContext) -> str:
        captured.append(context)
        return "formatted prompt"

    monkeypatch.setattr(
        "app.core.orchestrator.orchestrator."
        "build_prompt_context",
        format_context,
    )
    llm = FakeLLM("Done")
    orchestrator = make_orchestrator(llm)

    await orchestrator.reason(make_state())

    assert len(captured) == 1
    context = captured[0]
    assert isinstance(context, AgentContext)
    assert context.user_id == "user-1"
    assert context.conversation_id == "conversation-1"
    assert context.message == "What is 2 + 2?"
    assert context.memories == ["remembered context"]
    assert llm.prompts == ["formatted prompt"]


@pytest.mark.anyio
async def test_reason_reads_user_tasks_and_includes_them_in_prompt():
    task = Task(
        user_id="user-1",
        title="Hangzhou trip",
        description="Plan a three-day trip.",
        status=TaskStatus.RUNNING,
    )

    class FakeTaskService:
        def __init__(self) -> None:
            self.user_ids: list[str] = []

        def list_tasks(self, user_id: str) -> list[Task]:
            self.user_ids.append(user_id)
            return [task]

    tasks = FakeTaskService()
    llm = FakeLLM("Done")
    orchestrator = make_orchestrator(
        llm,
        task_service=tasks,
    )

    await orchestrator.reason(make_state())

    assert tasks.user_ids == ["user-1"]
    prompt = llm.prompts[0]
    assert f'"task_id": "{task.task_id}"' in prompt
    assert '"title": "Hangzhou trip"' in prompt
    assert '"status": "RUNNING"' in prompt
