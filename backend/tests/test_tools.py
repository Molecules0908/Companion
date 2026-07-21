import pytest

from app.core.tools import (
    Tool,
    ToolExecutor,
    ToolRegistry,
)


class EchoTool(Tool):
    def __init__(self) -> None:
        self.calls = []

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
        self.calls.append(arguments)
        return arguments["value"]


def test_tool_is_abstract():
    with pytest.raises(TypeError):
        Tool()


def test_registry_registers_and_gets_tool():
    registry = ToolRegistry()
    tool = EchoTool()

    result = registry.register(tool)

    assert result is None
    assert registry.get("echo") is tool


def test_registry_rejects_duplicate_tool_name():
    registry = ToolRegistry()
    registry.register(EchoTool())

    with pytest.raises(ValueError) as exc_info:
        registry.register(EchoTool())

    assert str(exc_info.value) == (
        "Tool already registered: echo"
    )


def test_registry_raises_for_unknown_tool():
    registry = ToolRegistry()

    with pytest.raises(KeyError) as exc_info:
        registry.get("missing")

    assert exc_info.value.args == (
        "Tool not found: missing",
    )


@pytest.mark.anyio
async def test_executor_calls_tool_with_arguments_and_returns_result():
    registry = ToolRegistry()
    tool = EchoTool()
    registry.register(tool)
    executor = ToolExecutor(registry)
    expected = object()

    result = await executor.execute(
        tool_name="echo",
        arguments={
            "value": expected,
            "count": 2,
        },
    )

    assert result is expected
    assert tool.calls == [
        {
            "value": expected,
            "count": 2,
        }
    ]


@pytest.mark.anyio
async def test_executor_propagates_tool_exception():
    error = RuntimeError("tool failed")

    class FailingTool(Tool):
        @property
        def name(self) -> str:
            return "failing"

        @property
        def description(self) -> str:
            return "Always fail."

        async def execute(
            self,
            **arguments: object,
        ) -> object:
            raise error

    registry = ToolRegistry()
    registry.register(FailingTool())
    executor = ToolExecutor(registry)

    with pytest.raises(RuntimeError) as exc_info:
        await executor.execute(
            tool_name="failing",
            arguments={},
        )

    assert exc_info.value is error


@pytest.mark.anyio
async def test_executor_propagates_unknown_tool_error():
    executor = ToolExecutor(ToolRegistry())

    with pytest.raises(KeyError) as exc_info:
        await executor.execute(
            tool_name="missing",
            arguments={},
        )

    assert exc_info.value.args == (
        "Tool not found: missing",
    )
