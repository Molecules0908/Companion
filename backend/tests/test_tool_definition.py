from dataclasses import FrozenInstanceError

import pytest

from app.core.tools.definition import ToolDefinition
from app.core.tools.tool import Tool


class SimpleTool(Tool):
    @property
    def name(self) -> str:
        return "simple"

    @property
    def description(self) -> str:
        return "A simple tool."

    async def execute(
        self,
        **arguments: object,
    ) -> object:
        return arguments


def test_tool_definition_fields():
    parameters: dict[str, object] = {
        "type": "object",
        "properties": {},
    }
    definition = ToolDefinition(
        name="calculator",
        description="Calculate an expression.",
        parameters=parameters,
    )

    assert definition.name == "calculator"
    assert definition.description == "Calculate an expression."
    assert definition.parameters is parameters


def test_tool_definition_is_frozen():
    definition = ToolDefinition(
        name="calculator",
        description="Calculate an expression.",
        parameters={},
    )

    with pytest.raises(FrozenInstanceError):
        definition.name = "other"


def test_tool_has_default_definition():
    definition = SimpleTool().definition

    assert definition == ToolDefinition(
        name="simple",
        description="A simple tool.",
        parameters={
            "type": "object",
            "properties": {},
            "additionalProperties": False,
        },
    )


def test_tool_can_override_parameters():
    class ParameterizedTool(SimpleTool):
        @property
        def parameters(self) -> dict[str, object]:
            return {
                "type": "object",
                "properties": {
                    "value": {
                        "type": "string",
                    },
                },
                "required": ["value"],
            }

    tool = ParameterizedTool()

    assert tool.definition.parameters == tool.parameters


def test_definition_matches_tool_properties():
    tool = SimpleTool()

    definition = tool.definition

    assert definition.name == tool.name
    assert definition.description == tool.description
    assert definition.parameters == tool.parameters
