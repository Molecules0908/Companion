from dataclasses import dataclass

from app.core.agent.context import AgentContext
from app.core.agent.context_formatter import build_prompt_context
from app.core.agent.models import ToolResult
from app.core.tools.definition import ToolDefinition
from app.core.companion import CompanionProfile
from app.core.conversation import ConversationMessage
from app.core.emotion import EmotionState
from app.core.knowledge import KnowledgeChunk


def make_context(**overrides) -> AgentContext:
    values = {
        "user_id": "user-1",
        "conversation_id": "conversation-1",
        "message": "Hello",
        "memories": [],
        "personality": None,
        "emotion": None,
        "tools": [],
        "observations": [],
    }
    values.update(overrides)
    return AgentContext(**values)


def test_empty_context_generates_all_sections():
    prompt = build_prompt_context(make_context())

    assert "Personality:\n" in prompt
    assert "Memories:\n" in prompt
    assert "Available Tools:\n[]" in prompt
    assert "Tool Observations:\n" in prompt
    assert "User Message:\nHello" in prompt


def test_memories_enter_prompt():
    prompt = build_prompt_context(
        make_context(memories=["likes AI", "uses Python"])
    )

    assert (
        "User Memory:\n"
        "- likes AI\n"
        "- uses Python"
    ) in prompt


def test_empty_memories_keep_legacy_prompt_section():
    prompt = build_prompt_context(make_context(memories=[]))

    assert "Memories:\n\n" in prompt
    assert "User Memory:" not in prompt


def test_recent_conversation_enters_prompt_without_current_duplication():
    history = [
        ConversationMessage(
            conversation_id="conversation-1",
            user_id="user-1",
            role="user",
            content="Earlier question",
        ),
        ConversationMessage(
            conversation_id="conversation-1",
            user_id="user-1",
            role="assistant",
            content="Earlier answer",
        ),
    ]
    prompt = build_prompt_context(
        make_context(
            message="Current question",
            memories=["name: Nova"],
            conversation_history=history,
        )
    )

    assert "User Memory:\n- name: Nova" in prompt
    assert (
        "Recent Conversation:\n"
        "User:\nEarlier question\n\n"
        "Assistant:\nEarlier answer"
    ) in prompt
    assert "Current User:\nCurrent question" in prompt
    assert "User Message:\nCurrent question" not in prompt


def test_empty_conversation_history_keeps_old_user_message_section():
    prompt = build_prompt_context(
        make_context(conversation_history=[])
    )

    assert "Recent Conversation:" not in prompt
    assert "User Message:\nHello" in prompt


def test_current_user_emotion_enters_prompt():
    prompt = build_prompt_context(
        make_context(
            emotion_state=EmotionState(
                emotion="tired",
                intensity=1.0,
            )
        )
    )

    assert (
        "Current User Emotion:\n"
        "Emotion: tired\n"
        "Intensity: 1.0"
    ) in prompt


def test_missing_user_emotion_keeps_old_prompt():
    prompt = build_prompt_context(
        make_context(emotion_state=None)
    )

    assert "Current User Emotion:" not in prompt


def test_relevant_knowledge_enters_prompt_in_input_order():
    prompt = build_prompt_context(
        make_context(
            knowledge_context=[
                KnowledgeChunk(
                    content="First content",
                    source="First Guide",
                ),
                KnowledgeChunk(
                    content="Second content",
                    source="Second Guide",
                ),
            ]
        )
    )

    section = (
        "Relevant Knowledge:\n"
        "Source: First Guide\n"
        "Content:\n"
        "First content\n\n"
        "Source: Second Guide\n"
        "Content:\n"
        "Second content"
    )
    assert section in prompt
    assert prompt.index("First Guide") < prompt.index(
        "Second Guide"
    )


def test_empty_knowledge_context_keeps_old_prompt():
    prompt = build_prompt_context(
        make_context(knowledge_context=[])
    )

    assert "Relevant Knowledge:" not in prompt


def test_memory_conversation_emotions_and_knowledge_coexist():
    @dataclass
    class CompanionEmotion:
        current: str
        intensity: float

    prompt = build_prompt_context(
        make_context(
            memories=["name: Nova"],
            emotion=CompanionEmotion(
                current="calm",
                intensity=0.5,
            ),
            emotion_state=EmotionState(
                emotion="happy",
                intensity=1.0,
            ),
            conversation_history=[
                ConversationMessage(
                    conversation_id="conversation-1",
                    user_id="user-1",
                    role="assistant",
                    content="Earlier reply",
                )
            ],
            knowledge_context=[
                KnowledgeChunk(
                    content="External fact",
                    source="Guide",
                )
            ],
        )
    )

    assert "User Memory:\n- name: Nova" in prompt
    assert "Current emotion: calm" in prompt
    assert "Current User Emotion:" in prompt
    assert "Assistant:\nEarlier reply" in prompt
    assert "Relevant Knowledge:" in prompt
    assert "Source: Guide" in prompt


def test_tool_definition_enters_prompt():
    prompt = build_prompt_context(
        make_context(
            tools=[
                ToolDefinition(
                    name="calculator",
                    description="Calculate.",
                    parameters={"type": "object"},
                )
            ]
        )
    )

    assert '"name": "calculator"' in prompt
    assert '"description": "Calculate."' in prompt
    assert '"type": "object"' in prompt


def test_tool_result_enters_prompt():
    prompt = build_prompt_context(
        make_context(
            observations=[
                ToolResult(
                    call_id="call-1",
                    tool_name="calculator",
                    error="ValueError: invalid",
                )
            ]
        )
    )

    assert "call_id=call-1" in prompt
    assert "tool_name=calculator" in prompt
    assert "result=None" in prompt
    assert "error=ValueError: invalid" in prompt


def test_context_sections_have_stable_order():
    prompt = build_prompt_context(make_context())

    positions = [
        prompt.index("Personality:"),
        prompt.index("Memories:"),
        prompt.index("Available Tools:"),
        prompt.index("Tool Observations:"),
        prompt.index("User Message:"),
    ]
    assert positions == sorted(positions)


def test_personality_and_emotion_enter_prompt():
    @dataclass
    class Personality:
        name: str
        style: str
        traits: list[str]

    @dataclass
    class Emotion:
        current: str
        intensity: float

    prompt = build_prompt_context(
        make_context(
            personality=Personality(
                name="Companion",
                style="warm",
                traits=["helpful"],
            ),
            emotion=Emotion(
                current="calm",
                intensity=0.5,
            ),
            emotion_state=EmotionState(
                emotion="anxious",
                intensity=1.0,
            ),
        )
    )

    assert "Name: Companion" in prompt
    assert "Style: warm" in prompt
    assert "Traits: helpful" in prompt
    assert "Current emotion: calm" in prompt
    assert "Intensity: 0.5" in prompt
    assert "Current User Emotion:" in prompt
    assert "Emotion: anxious" in prompt


def test_companion_profile_enters_prompt():
    prompt = build_prompt_context(
        make_context(
            personality=CompanionProfile(
                name="Nova",
                personality="patient, curious",
                speaking_style="warm and concise",
            )
        )
    )

    assert "Name: Nova" in prompt
    assert "Personality: patient, curious" in prompt
    assert "Speaking Style: warm and concise" in prompt
