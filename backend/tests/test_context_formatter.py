from dataclasses import dataclass

from app.core.agent.context import AgentContext
from app.core.agent.context_formatter import build_prompt_context
from app.core.agent.models import ToolResult
from app.core.tools.definition import ToolDefinition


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

    assert "likes AI\nuses Python" in prompt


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
        )
    )

    assert "Name: Companion" in prompt
    assert "Style: warm" in prompt
    assert "Traits: helpful" in prompt
    assert "Current emotion: calm" in prompt
    assert "Intensity: 0.5" in prompt
