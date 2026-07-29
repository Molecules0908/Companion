import pytest

from app.core.emotion import EmotionState
from app.core.agent import (
    AgentController,
    AgentState,
    FinalAnswer,
    ToolCall,
    ToolResult,
)


class RecordingLoop:
    def __init__(self) -> None:
        self.states: list[AgentState] = []
        self.initial_values = None

    async def run(
        self,
        state: AgentState,
    ) -> FinalAnswer:
        self.states.append(state)
        self.initial_values = (
            state.current_step,
            list(state.tool_calls),
            list(state.tool_results),
            state.final_response,
        )
        state.current_step = 1
        state.tool_calls.append(
            ToolCall(
                call_id="call-1",
                tool_name="echo",
                arguments={"value": "hello"},
            )
        )
        state.tool_results.append(
            ToolResult(
                call_id="call-1",
                tool_name="echo",
                result="hello",
            )
        )
        state.final_response = "state response"
        return FinalAnswer(response="loop response")


@pytest.mark.anyio
async def test_creates_state_calls_loop_and_returns_final_response():
    loop = RecordingLoop()
    controller = AgentController(loop)

    result = await controller.run(
        user_id="user-1",
        conversation_id="conversation-1",
        current_message_id="message-current",
        message="Hello",
        emotion_state=EmotionState(
            emotion="tired",
            intensity=1.0,
        ),
    )

    assert len(loop.states) == 1
    state = loop.states[0]
    assert state.user_id == "user-1"
    assert state.conversation_id == "conversation-1"
    assert state.user_message == "Hello"
    assert state.current_message_id == "message-current"
    assert state.emotion_state == EmotionState(
        emotion="tired",
        intensity=1.0,
    )
    assert loop.initial_values == (0, [], [], None)
    assert result == "state response"


@pytest.mark.anyio
async def test_preserves_state_data_updated_by_loop():
    loop = RecordingLoop()
    controller = AgentController(loop)

    await controller.run(
        user_id="user-1",
        conversation_id="conversation-1",
        message="Hello",
    )

    state = loop.states[0]
    assert state.emotion_state is None
    assert state.current_step == 1
    assert state.tool_calls[0].call_id == "call-1"
    assert state.tool_results[0].call_id == "call-1"
    assert state.final_response == "state response"


@pytest.mark.anyio
async def test_propagates_loop_exception():
    error = RuntimeError("loop failed")

    class FailingLoop:
        async def run(
            self,
            state: AgentState,
        ) -> FinalAnswer:
            raise error

    controller = AgentController(FailingLoop())

    with pytest.raises(RuntimeError) as exc_info:
        await controller.run(
            user_id="user-1",
            conversation_id="conversation-1",
            message="Hello",
        )

    assert exc_info.value is error


@pytest.mark.anyio
async def test_raises_when_loop_has_no_final_response():
    class IncompleteLoop:
        async def run(
            self,
            state: AgentState,
        ) -> FinalAnswer:
            return FinalAnswer(response="unused")

    controller = AgentController(IncompleteLoop())

    with pytest.raises(RuntimeError) as exc_info:
        await controller.run(
            user_id="user-1",
            conversation_id="conversation-1",
            message="Hello",
        )

    assert str(exc_info.value) == (
        "Agent loop completed without a final response"
    )
