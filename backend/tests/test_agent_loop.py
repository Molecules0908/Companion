import pytest

from app.core.agent import (
    AgentLoop,
    AgentLoopLimitExceeded,
    AgentState,
    FinalAnswer,
    ToolCall,
)


class StubReasoner:
    def __init__(self, *decisions) -> None:
        self.decisions = list(decisions)
        self.calls: list[AgentState] = []

    async def reason(self, state: AgentState):
        self.calls.append(state)
        decision = self.decisions.pop(0)
        if isinstance(decision, BaseException):
            raise decision
        return decision


class StubToolProvider:
    def __init__(self, *results) -> None:
        self.results = list(results)
        self.calls: list[tuple[str, dict[str, object]]] = []

    async def execute(
        self,
        tool_name: str,
        arguments: dict[str, object],
    ) -> object:
        self.calls.append((tool_name, arguments))
        result = self.results.pop(0)
        if isinstance(result, BaseException):
            raise result
        return result


def make_state() -> AgentState:
    return AgentState(
        user_id="user-1",
        user_message="Help me",
        conversation_id="conversation-1",
    )


@pytest.mark.anyio
async def test_returns_direct_final_answer():
    answer = FinalAnswer(response="Done")
    reasoner = StubReasoner(answer)
    tools = StubToolProvider()
    state = make_state()

    result = await AgentLoop(reasoner, tools).run(state)

    assert result is answer
    assert state.final_response == "Done"
    assert state.current_step == 1
    assert state.tool_calls == []
    assert state.tool_results == []


@pytest.mark.anyio
async def test_executes_tool_call_then_returns_final_answer():
    call = ToolCall(
        call_id="call-1",
        tool_name="calculator",
        arguments={"expression": "2 + 2"},
    )
    answer = FinalAnswer(response="4")
    reasoner = StubReasoner(call, answer)
    tools = StubToolProvider(4)
    state = make_state()

    result = await AgentLoop(reasoner, tools).run(state)

    assert result is answer
    assert tools.calls == [
        ("calculator", {"expression": "2 + 2"})
    ]
    assert state.tool_calls == [call]
    assert len(state.tool_results) == 1
    assert state.tool_results[0].call_id == call.call_id
    assert state.tool_results[0].result == 4
    assert state.tool_results[0].error is None
    assert state.current_step == 2


@pytest.mark.anyio
async def test_executes_multiple_tool_calls():
    first = ToolCall(
        call_id="call-1",
        tool_name="first",
        arguments={},
    )
    second = ToolCall(
        call_id="call-2",
        tool_name="second",
        arguments={"value": 1},
    )
    reasoner = StubReasoner(
        first,
        second,
        FinalAnswer(response="Done"),
    )
    tools = StubToolProvider("one", "two")
    state = make_state()

    await AgentLoop(reasoner, tools).run(state)

    assert state.tool_calls == [first, second]
    assert [result.result for result in state.tool_results] == [
        "one",
        "two",
    ]
    assert [result.call_id for result in state.tool_results] == [
        "call-1",
        "call-2",
    ]
    assert state.current_step == 3


@pytest.mark.anyio
async def test_converts_tool_exception_to_observation():
    call = ToolCall(
        call_id="call-1",
        tool_name="failing",
        arguments={},
    )
    reasoner = StubReasoner(
        call,
        FinalAnswer(response="Recovered"),
    )
    tools = StubToolProvider(RuntimeError("tool failed"))
    state = make_state()

    result = await AgentLoop(reasoner, tools).run(state)

    assert result.response == "Recovered"
    assert state.tool_results[0].call_id == "call-1"
    assert state.tool_results[0].result is None
    assert state.tool_results[0].error == (
        "RuntimeError: tool failed"
    )


@pytest.mark.anyio
async def test_does_not_catch_base_exception_from_tool():
    call = ToolCall(
        call_id="call-1",
        tool_name="cancelled",
        arguments={},
    )
    reasoner = StubReasoner(call)
    tools = StubToolProvider(KeyboardInterrupt())
    state = make_state()

    with pytest.raises(KeyboardInterrupt):
        await AgentLoop(reasoner, tools).run(state)

    assert state.tool_results == []


@pytest.mark.anyio
async def test_propagates_reasoner_exception():
    error = RuntimeError("reason failed")
    reasoner = StubReasoner(error)
    state = make_state()

    with pytest.raises(RuntimeError) as exc_info:
        await AgentLoop(
            reasoner,
            StubToolProvider(),
        ).run(state)

    assert exc_info.value is error


@pytest.mark.anyio
async def test_raises_when_max_steps_is_reached():
    first = ToolCall(
        call_id="call-1",
        tool_name="first",
        arguments={},
    )
    second = ToolCall(
        call_id="call-2",
        tool_name="second",
        arguments={},
    )
    reasoner = StubReasoner(first, second)
    tools = StubToolProvider("one", "two")
    state = make_state()

    with pytest.raises(AgentLoopLimitExceeded) as exc_info:
        await AgentLoop(
            reasoner,
            tools,
            max_steps=2,
        ).run(state)

    assert str(exc_info.value) == (
        "Agent loop exceeded max steps: 2"
    )
    assert state.current_step == 2
    assert state.tool_calls == [first, second]
    assert len(state.tool_results) == 2
