from dataclasses import FrozenInstanceError

import pytest

from app.core.agent.context import AgentContext
from app.core.agent.models import ToolResult
from app.core.tools.definition import ToolDefinition
from app.plugins.tools.calculator import CalculatorTool


def test_agent_context_preserves_all_fields():
    personality = object()
    emotion = object()
    tool = ToolDefinition(
        name="calculator",
        description="Calculate.",
        parameters={},
    )
    observation = ToolResult(
        call_id="call-1",
        tool_name="calculator",
        result="4",
    )
    context = AgentContext(
        user_id="user-1",
        conversation_id="conversation-1",
        message="What is 2 + 2?",
        memories=["memory"],
        personality=personality,
        emotion=emotion,
        tools=[tool],
        observations=[observation],
    )

    assert context.user_id == "user-1"
    assert context.conversation_id == "conversation-1"
    assert context.message == "What is 2 + 2?"
    assert context.memories == ["memory"]
    assert context.personality is personality
    assert context.emotion is emotion
    assert context.tools == [tool]
    assert context.observations == [observation]


def test_agent_context_is_frozen():
    context = AgentContext(
        user_id="user-1",
        conversation_id="conversation-1",
        message="Hello",
        memories=[],
        personality=None,
        emotion=None,
        tools=[],
        observations=[],
    )

    with pytest.raises(FrozenInstanceError):
        context.message = "Changed"


def test_agent_context_rejects_tool_instances():
    with pytest.raises(TypeError) as exc_info:
        AgentContext(
            user_id="user-1",
            conversation_id="conversation-1",
            message="Hello",
            memories=[],
            personality=None,
            emotion=None,
            tools=[CalculatorTool()],
            observations=[],
        )

    assert str(exc_info.value) == (
        "AgentContext tools must contain ToolDefinition values"
    )
