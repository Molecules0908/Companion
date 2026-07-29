from dataclasses import FrozenInstanceError

import pytest

from app.core.agent.context import AgentContext
from app.core.agent.models import ToolResult
from app.core.conversation import ConversationMessage
from app.core.emotion import EmotionState
from app.core.knowledge import KnowledgeChunk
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
    assert context.conversation_history == []
    assert context.emotion_state is None
    assert context.knowledge_context == []


def test_agent_context_preserves_conversation_history():
    history = [
        ConversationMessage(
            conversation_id="conversation-1",
            user_id="user-1",
            role="user",
            content="Earlier",
        )
    ]
    context = AgentContext(
        user_id="user-1",
        conversation_id="conversation-1",
        message="Current",
        memories=[],
        personality=None,
        emotion=None,
        tools=[],
        observations=[],
        conversation_history=history,
    )

    assert context.conversation_history == history


def test_agent_context_keeps_user_and_companion_emotion_separate():
    companion_emotion = object()
    user_emotion = EmotionState(
        emotion="anxious",
        intensity=1.0,
    )
    context = AgentContext(
        user_id="user-1",
        conversation_id="conversation-1",
        message="Current",
        memories=[],
        personality=None,
        emotion=companion_emotion,
        emotion_state=user_emotion,
        tools=[],
        observations=[],
    )

    assert context.emotion is companion_emotion
    assert context.emotion_state is user_emotion


def test_agent_context_preserves_knowledge_context():
    knowledge = [
        KnowledgeChunk(
            content="Knowledge",
            source="Guide",
        )
    ]
    context = AgentContext(
        user_id="user-1",
        conversation_id="conversation-1",
        message="Current",
        memories=[],
        personality=None,
        emotion=None,
        tools=[],
        observations=[],
        knowledge_context=knowledge,
    )

    assert context.knowledge_context == knowledge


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
