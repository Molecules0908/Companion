import pytest

from app.core.runtime.builder import build_tool_provider
from app.core.tools.provider import ExecutorToolProvider
from app.core.tools.tool import Tool
from app.core.tools.executor import ToolExecutor
from app.core.tools.registry import ToolRegistry


class EchoTool(Tool):
    @property
    def name(self) -> str:
        return "echo"

    @property
    def description(self) -> str:
        return "Return the supplied value."

    async def execute(
        self,
        **arguments: object,
    ) -> object:
        return arguments["value"]


@pytest.mark.anyio
async def test_provider_calls_executor_with_tool_name_and_arguments():
    class RecordingExecutor:
        def __init__(self) -> None:
            self.calls: list[tuple[str, dict[str, object]]] = []

        async def execute(
            self,
            tool_name: str,
            arguments: dict[str, object],
        ) -> object:
            self.calls.append((tool_name, arguments))
            return "result"

    executor = RecordingExecutor()
    provider = ExecutorToolProvider(executor)
    arguments: dict[str, object] = {"value": 42}

    await provider.execute("echo", arguments)

    assert executor.calls == [("echo", arguments)]


@pytest.mark.anyio
async def test_provider_returns_tool_result_unchanged():
    registry = ToolRegistry()
    registry.register(EchoTool())
    provider = ExecutorToolProvider(ToolExecutor(registry))
    expected = object()

    result = await provider.execute(
        "echo",
        {"value": expected},
    )

    assert result is expected


@pytest.mark.anyio
async def test_provider_propagates_tool_exception():
    error = RuntimeError("tool failed")

    class FailingTool(EchoTool):
        async def execute(
            self,
            **arguments: object,
        ) -> object:
            raise error

    registry = ToolRegistry()
    registry.register(FailingTool())
    provider = ExecutorToolProvider(ToolExecutor(registry))

    with pytest.raises(RuntimeError) as exc_info:
        await provider.execute("echo", {})

    assert exc_info.value is error


@pytest.mark.anyio
async def test_built_provider_propagates_unknown_tool_error():
    provider = build_tool_provider()

    with pytest.raises(KeyError) as exc_info:
        await provider.execute("missing", {})

    assert exc_info.value.args == (
        "Tool not found: missing",
    )
