from dataclasses import FrozenInstanceError

import pytest

from app.core.agent import (
    AgentDecision,
    AgentState,
    FinalAnswer,
    ToolCall,
    ToolResult,
)


def test_tool_call_fields():
    arguments: dict[str, object] = {
        "expression": "2 + 2",
    }
    tool_call = ToolCall(
        call_id="call-1",
        tool_name="calculator",
        arguments=arguments,
    )

    assert tool_call.call_id == "call-1"
    assert tool_call.tool_name == "calculator"
    assert tool_call.arguments is arguments


def test_tool_result_defaults():
    tool_result = ToolResult(
        call_id="call-1",
        tool_name="calculator",
    )

    assert tool_result.result is None
    assert tool_result.error is None


def test_final_answer_fields():
    answer = FinalAnswer(
        response="The result is 4.",
    )

    assert answer.response == "The result is 4."


@pytest.mark.parametrize(
    "model,field,value",
    [
        (
            ToolCall(
                call_id="call-1",
                tool_name="calculator",
                arguments={},
            ),
            "tool_name",
            "other",
        ),
        (
            ToolResult(
                call_id="call-1",
                tool_name="calculator",
            ),
            "error",
            "failed",
        ),
        (
            FinalAnswer(response="done"),
            "response",
            "changed",
        ),
    ],
)
def test_decision_models_are_frozen(model, field, value):
    with pytest.raises(FrozenInstanceError):
        setattr(model, field, value)


def test_agent_decision_accepts_tool_call_or_final_answer():
    decisions: list[AgentDecision] = [
        ToolCall(
            call_id="call-1",
            tool_name="calculator",
            arguments={},
        ),
        FinalAnswer(response="done"),
    ]

    assert isinstance(decisions[0], ToolCall)
    assert isinstance(decisions[1], FinalAnswer)


def test_agent_state_defaults():
    state = AgentState(
        user_id="user-1",
        user_message="What is 2 + 2?",
        conversation_id="conversation-1",
    )

    assert state.current_step == 0
    assert state.tool_calls == []
    assert state.tool_results == []
    assert state.final_response is None


def test_agent_state_can_be_updated():
    state = AgentState(
        user_id="user-1",
        user_message="What is 2 + 2?",
        conversation_id="conversation-1",
    )
    tool_call = ToolCall(
        call_id="call-1",
        tool_name="calculator",
        arguments={"expression": "2 + 2"},
    )
    tool_result = ToolResult(
        call_id="call-1",
        tool_name="calculator",
        result=4,
    )

    state.current_step = 1
    state.tool_calls.append(tool_call)
    state.tool_results.append(tool_result)
    state.final_response = "The result is 4."

    assert state.current_step == 1
    assert state.tool_calls == [tool_call]
    assert state.tool_results == [tool_result]
    assert state.final_response == "The result is 4."


def test_tool_call_and_result_are_linked_by_call_id():
    tool_call = ToolCall(
        call_id="call-1",
        tool_name="calculator",
        arguments={},
    )
    tool_result = ToolResult(
        call_id="call-1",
        tool_name="calculator",
        result=4,
    )

    assert tool_result.call_id == tool_call.call_id
