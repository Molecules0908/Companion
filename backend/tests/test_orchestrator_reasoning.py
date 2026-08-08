import json

import pytest

from app.core.agent import (
    AgentState,
    FinalAnswer,
    ToolCall,
    ToolResult,
)
from app.core.agent.context import AgentContext
from app.core.emotion import EmotionState
from app.core.context.conversation_context import ConversationContext
from app.core.contracts.llm import LLMProvider
from app.core.contracts.memory import MemoryProvider
from app.core.contracts.output import OutputAdapter
from app.core.orchestrator.orchestrator import (
    ConversationOrchestrator,
)
from app.core.tools.definition import ToolDefinition
from app.core.task import Task, TaskStatus
from app.core.companion import CompanionProfile
from app.core.conversation import ConversationMessage
from app.core.knowledge import KnowledgeChunk
from app.core.avatar import (
    AvatarExecutionContext,
    AvatarState,
)
from app.core.avatar.execution_context import (
    bind_avatar_execution_context,
    get_avatar_execution_context,
    reset_avatar_execution_context,
)
from app.modules.avatar.mock_controller import (
    MockAvatarController,
)
from app.core.companion.execution_context import (
    CompanionExecutionContext,
    bind_companion_execution_context,
    reset_companion_execution_context,
)


class FakeMemory(MemoryProvider):
    def __init__(self) -> None:
        self.calls: list[tuple[str, str]] = []
        self.all_calls: list[str] = []

    async def retrieve(
        self,
        user_id: str,
        query: str,
    ) -> list[str]:
        self.calls.append((user_id, query))
        return ["remembered context"]

    async def retrieve_all(
        self,
        user_id: str,
    ) -> list[str]:
        self.all_calls.append(user_id)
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
    personality=None,
    conversation=None,
    knowledge_retriever=None,
    avatar_controller=None,
    context_assembler=None,
) -> ConversationOrchestrator:
    return ConversationOrchestrator(
        memory=memory or FakeMemory(),
        llm=llm,
        output=FakeOutput(),
        tool_definitions=tool_definitions,
        task_service=task_service,
        personality=personality,
        conversation=conversation,
        knowledge_retriever=knowledge_retriever,
        avatar_controller=avatar_controller,
        context_assembler=context_assembler,
    )


class RecordingContextAssembler:
    def __init__(self) -> None:
        self.calls = []

    async def assemble(self, state, **values):
        self.calls.append((state, values))
        return AgentContext(
            user_id=state.user_id,
            conversation_id=state.conversation_id,
            message=state.user_message,
            memories=["assembled memory"],
            personality=None,
            emotion=None,
            tools=values["tools"],
            observations=list(state.tool_results),
            tasks=values["tasks"],
            avatar_state=values["avatar_state_factory"](),
            voice_context=values["voice_context_factory"](),
            knowledge_context=values["knowledge_context"],
        )


class LegacyPersonalityProvider:
    class Profile:
        name = "Legacy"
        style = "legacy style"
        traits = ["legacy trait"]

    def get_profile(self):
        return self.Profile()


class RecordingConversationProvider:
    def __init__(self) -> None:
        self.calls = []
        self.messages = [
            ConversationMessage(
                conversation_id="conversation-1",
                user_id="user-1",
                role="user",
                content="Previous message",
            )
        ]

    def get_recent_messages(
        self,
        conversation_id,
        user_id,
        limit=10,
        exclude_message_id=None,
    ):
        self.calls.append(
            (
                conversation_id,
                user_id,
                limit,
                exclude_message_id,
            )
        )
        return list(self.messages)


class RecordingKnowledgeRetriever:
    def __init__(
        self,
        chunks=None,
        *,
        error=None,
    ):
        self.chunks = list(chunks or [])
        self.error = error
        self.calls = []

    def retrieve(self, query, limit=5):
        self.calls.append((query, limit))
        if self.error is not None:
            raise self.error
        return list(self.chunks)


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

    assert memory.all_calls == ["user-1"]
    assert memory.calls == []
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
async def test_reason_delegates_agent_context_assembly():
    assembler = RecordingContextAssembler()
    llm = FakeLLM("Done")
    orchestrator = make_orchestrator(
        llm,
        context_assembler=assembler,
    )
    state = make_state()

    decision = await orchestrator.reason(state)

    assert decision == FinalAnswer(response="Done")
    assert len(assembler.calls) == 1
    assembled_state, values = assembler.calls[0]
    assert assembled_state is state
    assert values["profile"] is None
    assert values["tools"] == []
    assert values["tasks"] == []
    assert callable(values["avatar_state_factory"])
    assert callable(values["voice_context_factory"])
    assert values["knowledge_context"] == []
    assert "assembled memory" in llm.prompts[0]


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

    state = make_state()
    state.emotion_state = EmotionState(
        emotion="sad",
        intensity=1.0,
    )
    await orchestrator.reason(state)

    assert len(captured) == 1
    context = captured[0]
    assert isinstance(context, AgentContext)
    assert context.user_id == "user-1"
    assert context.conversation_id == "conversation-1"
    assert context.message == "What is 2 + 2?"
    assert context.memories == ["remembered context"]
    assert context.emotion_state == state.emotion_state
    assert llm.prompts == ["formatted prompt"]


@pytest.mark.anyio
async def test_reason_reads_prior_conversation_and_excludes_current():
    conversation = RecordingConversationProvider()
    llm = FakeLLM("Done")
    state = make_state()
    state.current_message_id = "message-current"
    orchestrator = make_orchestrator(
        llm,
        conversation=conversation,
    )

    await orchestrator.reason(state)

    assert conversation.calls == [
        (
            "conversation-1",
            "user-1",
            10,
            "message-current",
        )
    ]
    prompt = llm.prompts[0]
    assert "Previous message" in prompt
    assert "Current User:\nWhat is 2 + 2?" in prompt


@pytest.mark.anyio
async def test_reason_retrieves_knowledge_for_current_message():
    first = KnowledgeChunk(
        content="First fact",
        source="First Guide",
    )
    second = KnowledgeChunk(
        content="Second fact",
        source="Second Guide",
    )
    retriever = RecordingKnowledgeRetriever(
        [second, first]
    )
    llm = FakeLLM("Done")
    orchestrator = make_orchestrator(
        llm,
        knowledge_retriever=retriever,
    )

    await orchestrator.reason(make_state())

    assert retriever.calls == [("What is 2 + 2?", 5)]
    prompt = llm.prompts[0]
    assert "Relevant Knowledge:" in prompt
    assert prompt.index("Second Guide") < prompt.index(
        "First Guide"
    )


@pytest.mark.anyio
async def test_reason_without_retriever_preserves_old_prompt():
    llm = FakeLLM("Done")

    await make_orchestrator(llm).reason(make_state())

    assert "Relevant Knowledge:" not in llm.prompts[0]


@pytest.mark.anyio
async def test_reason_propagates_knowledge_retriever_exception():
    error = RuntimeError("knowledge failed")
    retriever = RecordingKnowledgeRetriever(error=error)
    llm = FakeLLM("unused")
    orchestrator = make_orchestrator(
        llm,
        knowledge_retriever=retriever,
    )

    with pytest.raises(RuntimeError) as exc_info:
        await orchestrator.reason(make_state())

    assert exc_info.value is error
    assert llm.prompts == []


@pytest.mark.anyio
async def test_reason_decides_avatar_from_complete_agent_context():
    selected = AvatarState(
        status="idle",
        expression="happy",
        action="wave",
    )
    controller = MockAvatarController(selected)
    conversation = RecordingConversationProvider()
    retriever = RecordingKnowledgeRetriever(
        [
            KnowledgeChunk(
                content="Knowledge",
                source="Guide",
            )
        ]
    )
    state = make_state()
    state.emotion_state = EmotionState(
        emotion="happy",
        intensity=1.0,
    )
    orchestrator = make_orchestrator(
        FakeLLM("Done"),
        conversation=conversation,
        knowledge_retriever=retriever,
        avatar_controller=controller,
    )
    token = bind_avatar_execution_context(
        AvatarExecutionContext(
            avatar_state=AvatarState.default()
        )
    )
    try:
        await orchestrator.reason(state)
        current = get_avatar_execution_context()
        assert current is not None
        assert current.avatar_state is selected
    finally:
        reset_avatar_execution_context(token)

    context = controller.contexts[0]
    assert context.memories == ["remembered context"]
    assert context.conversation_history == conversation.messages
    assert context.emotion_state == state.emotion_state
    assert context.knowledge_context == retriever.chunks


@pytest.mark.anyio
async def test_reason_without_avatar_controller_keeps_bound_default():
    default = AvatarState.default()
    token = bind_avatar_execution_context(
        AvatarExecutionContext(avatar_state=default)
    )
    try:
        await make_orchestrator(
            FakeLLM("Done")
        ).reason(make_state())
        current = get_avatar_execution_context()
        assert current is not None
        assert current.avatar_state is default
    finally:
        reset_avatar_execution_context(token)


@pytest.mark.anyio
async def test_reason_avatar_controller_exception_is_fail_open():
    error = RuntimeError("avatar failed")
    controller = MockAvatarController(
        AvatarState.default(),
        error=error,
    )
    orchestrator = make_orchestrator(
        FakeLLM("Done"),
        avatar_controller=controller,
    )

    decision = await orchestrator.reason(make_state())

    assert decision == FinalAnswer(response="Done")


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


@pytest.mark.anyio
async def test_reason_prefers_request_companion_profile():
    llm = FakeLLM("Done")
    orchestrator = make_orchestrator(
        llm,
        personality=LegacyPersonalityProvider(),
    )
    context = CompanionExecutionContext(
        profile=CompanionProfile(
            name="Nova",
            personality="patient",
            speaking_style="warm",
        )
    )
    token = bind_companion_execution_context(context)
    try:
        await orchestrator.reason(make_state())
    finally:
        reset_companion_execution_context(token)

    prompt = llm.prompts[0]
    assert "Name: Nova" in prompt
    assert "Personality: patient" in prompt
    assert "Speaking Style: warm" in prompt
    assert "Legacy" not in prompt


@pytest.mark.anyio
async def test_reason_falls_back_to_legacy_personality():
    llm = FakeLLM("Done")
    orchestrator = make_orchestrator(
        llm,
        personality=LegacyPersonalityProvider(),
    )

    await orchestrator.reason(make_state())

    prompt = llm.prompts[0]
    assert "Name: Legacy" in prompt
    assert "Style: legacy style" in prompt
    assert "Traits: legacy trait" in prompt
