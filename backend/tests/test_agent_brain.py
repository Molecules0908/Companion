import asyncio
import json

import pytest

from app.core.agent import AgentContext, FinalAnswer, ToolCall, ToolResult
from app.core.companion import CompanionProfile
from app.core.llm import LLMResponse
from app.core.task import Task, TaskStatus
from app.core.tools.definition import ToolDefinition
from app.modules.agent import AgentBrain
from app.modules.llm import LLMService


class RecordingLLMProvider:
    def __init__(self, content: str | Exception):
        self.content = content
        self.prompts: list[str] = []

    async def generate(self, prompt: str) -> LLMResponse:
        self.prompts.append(prompt)
        if isinstance(self.content, Exception):
            raise self.content
        return LLMResponse(
            content=self.content,
            provider="fake",
            model="fake-model",
        )


def make_context() -> AgentContext:
    return AgentContext(
        user_id="user-1",
        conversation_id="conversation-1",
        message="Please calculate this.",
        memories=["likes concise answers"],
        personality=CompanionProfile(
            name="Nova",
            personality="patient",
            speaking_style="warm",
        ),
        emotion=None,
        tools=[
            ToolDefinition(
                name="calculator",
                description="Calculate an expression.",
                parameters={"type": "object"},
            )
        ],
        observations=[
            ToolResult(
                call_id="previous-call",
                tool_name="calculator",
                result=2,
            )
        ],
        tasks=[
            Task(
                user_id="user-1",
                title="Finish calculation",
                description="Calculate the requested expression.",
                status=TaskStatus.RUNNING,
            )
        ],
    )


def test_agent_brain_builds_prompt_from_complete_agent_context():
    provider = RecordingLLMProvider("Done")
    brain = AgentBrain(LLMService(provider))
    context = make_context()

    decision = asyncio.run(brain.reason(context))

    assert decision == FinalAnswer(response="Done")
    prompt = provider.prompts[0]
    assert "Name: Nova" in prompt
    assert "Personality: patient" in prompt
    assert "Speaking Style: warm" in prompt
    assert "User Memory:\n- likes concise answers" in prompt
    assert "Please calculate this." in prompt
    assert "conversation-1" in prompt
    assert '"name": "calculator"' in prompt
    assert "previous-call" in prompt
    assert '"title": "Finish calculation"' in prompt


def test_agent_brain_parses_tool_call_response_content():
    content = json.dumps(
        {
            "call_id": "call-1",
            "tool_name": "calculator",
            "arguments": {"expression": "2 + 2"},
        }
    )
    brain = AgentBrain(
        LLMService(RecordingLLMProvider(content))
    )

    decision = asyncio.run(brain.reason(make_context()))

    assert decision == ToolCall(
        call_id="call-1",
        tool_name="calculator",
        arguments={"expression": "2 + 2"},
    )


def test_agent_brain_propagates_llm_service_exception_unchanged():
    error = RuntimeError("provider failed")
    brain = AgentBrain(
        LLMService(RecordingLLMProvider(error))
    )

    with pytest.raises(RuntimeError) as exc_info:
        asyncio.run(brain.reason(make_context()))

    assert exc_info.value is error


def test_agent_brain_does_not_modify_agent_context():
    provider = RecordingLLMProvider("Done")
    brain = AgentBrain(LLMService(provider))
    context = make_context()
    original = (
        context.user_id,
        context.conversation_id,
        context.message,
        list(context.memories),
        context.personality,
        list(context.tools),
        list(context.observations),
        list(context.tasks),
    )

    asyncio.run(brain.reason(context))

    assert (
        context.user_id,
        context.conversation_id,
        context.message,
        context.memories,
        context.personality,
        context.tools,
        context.observations,
        context.tasks,
    ) == original
