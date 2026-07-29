import json
from dataclasses import asdict

import pytest

from app.core.agent import (
    AgentLoop,
    AgentLoopLimitExceeded,
    AgentState,
    FinalAnswer,
    ToolCall,
)
from app.core.tools.executor import ToolExecutor
from app.core.tools.provider import ExecutorToolProvider
from app.core.tools.registry import ToolRegistry


class SequenceReasoner:
    def __init__(self, *decisions) -> None:
        self.decisions = list(decisions)

    async def reason(self, state: AgentState):
        return self.decisions.pop(0)


class ResultProvider:
    def __init__(self, result: object) -> None:
        self.result = result

    async def execute(
        self,
        tool_name: str,
        arguments: dict[str, object],
    ) -> object:
        return self.result


class FailingProvider:
    def __init__(self, error: Exception) -> None:
        self.error = error

    async def execute(
        self,
        tool_name: str,
        arguments: dict[str, object],
    ) -> object:
        raise self.error


def make_state() -> AgentState:
    return AgentState(
        user_id="user-1",
        user_message="Use a tool",
        conversation_id="conversation-1",
    )


def make_call(
    tool_name: str = "calculator",
    call_id: str = "call-1",
) -> ToolCall:
    return ToolCall(
        call_id=call_id,
        tool_name=tool_name,
        arguments={},
    )


@pytest.mark.anyio
async def test_successful_tool_result_keeps_tool_name():
    state = make_state()
    reasoner = SequenceReasoner(
        make_call(),
        FinalAnswer(response="Done"),
    )

    await AgentLoop(
        reasoner,
        ResultProvider("42"),
    ).run(state)

    result = state.tool_results[0]
    assert result.tool_name == "calculator"
    assert result.result == "42"
    assert result.error is None


@pytest.mark.anyio
async def test_tool_exception_becomes_observation_and_loop_continues():
    state = make_state()
    reasoner = SequenceReasoner(
        make_call(),
        FinalAnswer(response="Recovered"),
    )

    answer = await AgentLoop(
        reasoner,
        FailingProvider(ValueError("invalid expression")),
    ).run(state)

    assert answer.response == "Recovered"
    result = state.tool_results[0]
    assert result.call_id == "call-1"
    assert result.tool_name == "calculator"
    assert result.result is None
    assert result.error == "ValueError: invalid expression"


@pytest.mark.anyio
async def test_unknown_tool_becomes_observation():
    state = make_state()
    reasoner = SequenceReasoner(
        make_call(tool_name="unknown_tool"),
        FinalAnswer(response="Unavailable"),
    )
    provider = ExecutorToolProvider(
        ToolExecutor(ToolRegistry())
    )

    answer = await AgentLoop(reasoner, provider).run(state)

    assert answer.response == "Unavailable"
    result = state.tool_results[0]
    assert result.tool_name == "unknown_tool"
    assert result.result is None
    assert result.error == "Tool not found: unknown_tool"


@pytest.mark.anyio
async def test_error_observation_is_json_serializable():
    state = make_state()
    error = ValueError("invalid expression")
    reasoner = SequenceReasoner(
        make_call(),
        FinalAnswer(response="Recovered"),
    )

    await AgentLoop(
        reasoner,
        FailingProvider(error),
    ).run(state)

    serialized = json.dumps(asdict(state.tool_results[0]))
    assert "invalid expression" in serialized
    assert state.tool_results[0].error is not error


@pytest.mark.anyio
async def test_repeated_tool_failures_respect_max_steps():
    state = make_state()
    reasoner = SequenceReasoner(
        make_call(call_id="call-1"),
        make_call(call_id="call-2"),
    )

    with pytest.raises(AgentLoopLimitExceeded):
        await AgentLoop(
            reasoner,
            FailingProvider(RuntimeError("failed")),
            max_steps=2,
        ).run(state)

    assert state.current_step == 2
    assert [result.call_id for result in state.tool_results] == [
        "call-1",
        "call-2",
    ]
    assert all(
        result.tool_name == "calculator"
        for result in state.tool_results
    )
