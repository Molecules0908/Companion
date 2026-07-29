import pytest

from app.core.tools import (
    Tool,
    ToolExecutor,
    ToolRegistry,
)
from app.core.tools.definition import ToolDefinition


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


class DefinedTool(Tool):
    def __init__(
        self,
        name: str,
        description: str,
        parameters: dict[str, object] | None = None,
    ) -> None:
        self._name = name
        self._description = description
        self._parameters = parameters

    @property
    def name(self) -> str:
        return self._name

    @property
    def description(self) -> str:
        return self._description

    @property
    def parameters(self) -> dict[str, object]:
        if self._parameters is None:
            return super().parameters
        return self._parameters

    async def execute(
        self,
        **arguments: object,
    ) -> object:
        return arguments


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


def test_registry_lists_no_definitions_when_empty():
    registry = ToolRegistry()

    assert registry.list_definitions() == []


def test_registry_lists_registered_tool_definition():
    parameters: dict[str, object] = {
        "type": "object",
        "properties": {
            "query": {"type": "string"},
        },
    }
    registry = ToolRegistry()
    registry.register(
        DefinedTool(
            "search",
            "Search for information.",
            parameters,
        )
    )

    definitions = registry.list_definitions()

    assert definitions == [
        ToolDefinition(
            name="search",
            description="Search for information.",
            parameters=parameters,
        )
    ]
    assert isinstance(definitions[0], ToolDefinition)
    assert not isinstance(definitions[0], Tool)


def test_registry_lists_definitions_sorted_by_name():
    registry = ToolRegistry()
    registry.register(DefinedTool("weather", "Weather."))
    registry.register(
        DefinedTool("calculator", "Calculate.")
    )
    registry.register(DefinedTool("search", "Search."))

    definitions = registry.list_definitions()

    assert [definition.name for definition in definitions] == [
        "calculator",
        "search",
        "weather",
    ]


def test_definition_list_changes_do_not_affect_registry():
    registry = ToolRegistry()
    tool = DefinedTool("search", "Search.")
    registry.register(tool)
    definitions = registry.list_definitions()

    definitions.clear()

    assert registry.get("search") is tool
    assert [
        definition.name
        for definition in registry.list_definitions()
    ] == ["search"]


def test_registry_returns_independent_definition_lists():
    registry = ToolRegistry()
    registry.register(DefinedTool("search", "Search."))

    first = registry.list_definitions()
    second = registry.list_definitions()
    first.clear()

    assert first is not second
    assert [definition.name for definition in second] == [
        "search"
    ]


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
