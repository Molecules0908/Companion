import asyncio

import pytest

from app.core.agent import AgentController, FinalAnswer
from app.core.tools.execution_context import (
    ToolExecutionContext,
    bind_tool_execution_context,
    get_tool_execution_context,
    reset_tool_execution_context,
)
from app.core.tools.provider import ExecutorToolProvider


def test_context_is_absent_by_default():
    assert get_tool_execution_context() is None


def test_context_token_reset_restores_previous_value():
    outer = ToolExecutionContext(user_id="outer-user")
    inner = ToolExecutionContext(user_id="inner-user")
    outer_token = bind_tool_execution_context(outer)

    try:
        inner_token = bind_tool_execution_context(inner)
        assert get_tool_execution_context() is inner

        reset_tool_execution_context(inner_token)

        assert get_tool_execution_context() is outer
    finally:
        reset_tool_execution_context(outer_token)

    assert get_tool_execution_context() is None


class ContextRecordingLoop:
    def __init__(
        self,
        *,
        error: Exception | None = None,
    ) -> None:
        self.error = error
        self.contexts: list[ToolExecutionContext | None] = []

    async def run(self, state) -> FinalAnswer:
        self.contexts.append(get_tool_execution_context())
        if self.error is not None:
            raise self.error
        state.final_response = "Done"
        return FinalAnswer(response="Done")


@pytest.mark.anyio
async def test_controller_sets_and_restores_context():
    loop = ContextRecordingLoop()
    controller = AgentController(loop)

    await controller.run(
        user_id="user-1",
        conversation_id="conversation-1",
        message="Create a task",
    )

    assert loop.contexts == [
        ToolExecutionContext(user_id="user-1")
    ]
    assert get_tool_execution_context() is None


@pytest.mark.anyio
async def test_controller_restores_context_after_error():
    error = RuntimeError("loop failed")
    loop = ContextRecordingLoop(error=error)
    controller = AgentController(loop)

    with pytest.raises(RuntimeError) as exc_info:
        await controller.run(
            user_id="user-1",
            conversation_id="conversation-1",
            message="Create a task",
        )

    assert exc_info.value is error
    assert get_tool_execution_context() is None


@pytest.mark.anyio
async def test_concurrent_controllers_isolate_user_context():
    ready = 0
    both_ready = asyncio.Event()

    class ConcurrentLoop:
        def __init__(self) -> None:
            self.user_ids: list[str | None] = []

        async def run(self, state) -> FinalAnswer:
            nonlocal ready
            context = get_tool_execution_context()
            self.user_ids.append(
                context.user_id if context else None
            )
            ready += 1
            if ready == 2:
                both_ready.set()
            await both_ready.wait()
            context = get_tool_execution_context()
            self.user_ids.append(
                context.user_id if context else None
            )
            state.final_response = "Done"
            return FinalAnswer(response="Done")

    first_loop = ConcurrentLoop()
    second_loop = ConcurrentLoop()

    await asyncio.gather(
        AgentController(first_loop).run(
            user_id="user-1",
            conversation_id="conversation-1",
            message="First",
        ),
        AgentController(second_loop).run(
            user_id="user-2",
            conversation_id="conversation-2",
            message="Second",
        ),
    )

    assert first_loop.user_ids == ["user-1", "user-1"]
    assert second_loop.user_ids == ["user-2", "user-2"]
    assert get_tool_execution_context() is None


class RecordingExecutor:
    def __init__(self) -> None:
        self.arguments: dict[str, object] | None = None

    async def execute(
        self,
        tool_name: str,
        arguments: dict[str, object],
    ) -> object:
        self.arguments = arguments
        return "result"


@pytest.mark.anyio
async def test_provider_injects_system_context_and_user_id():
    executor = RecordingExecutor()
    provider = ExecutorToolProvider(executor)
    arguments: dict[str, object] = {
        "user_id": "forged-user",
        "value": 1,
    }
    context = ToolExecutionContext(
        user_id="system-user"
    )
    token = bind_tool_execution_context(context)

    try:
        result = await provider.execute(
            "recording",
            arguments,
        )
    finally:
        reset_tool_execution_context(token)

    assert result == "result"
    assert executor.arguments == {
        "user_id": "system-user",
        "value": 1,
        "_tool_execution_context": context,
    }
    assert arguments == {
        "user_id": "forged-user",
        "value": 1,
    }


@pytest.mark.anyio
async def test_provider_leaves_arguments_unchanged_without_context():
    executor = RecordingExecutor()
    provider = ExecutorToolProvider(executor)
    arguments: dict[str, object] = {"value": 1}

    await provider.execute("recording", arguments)

    assert executor.arguments is arguments
