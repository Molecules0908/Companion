import pytest

from app.plugins.tools.calculator import CalculatorTool


def test_calculator_metadata():
    tool = CalculatorTool()

    assert tool.name == "calculator"
    assert tool.description == (
        "Calculate mathematical expressions."
    )
    assert tool.parameters == {
        "type": "object",
        "properties": {
            "expression": {
                "type": "string",
            },
        },
        "required": ["expression"],
        "additionalProperties": False,
    }


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("expression", "expected"),
    [
        ("1 + 2", "3"),
        ("10 - 3", "7"),
        ("123*456", "56088"),
        ("8 / 2", "4.0"),
        ("-(2 + 3)", "-5"),
    ],
)
async def test_calculator_evaluates_basic_expression(
    expression,
    expected,
):
    result = await CalculatorTool().execute(
        expression=expression
    )

    assert result == expected


@pytest.mark.anyio
@pytest.mark.parametrize(
    "expression",
    [
        "1 +",
        "2 ** 3",
        "__import__('os')",
        "value + 1",
    ],
)
async def test_calculator_rejects_invalid_expression(expression):
    with pytest.raises(ValueError) as exc_info:
        await CalculatorTool().execute(expression=expression)

    assert str(exc_info.value) == (
        "Invalid mathematical expression"
    )


@pytest.mark.anyio
async def test_calculator_reports_division_by_zero():
    with pytest.raises(ValueError) as exc_info:
        await CalculatorTool().execute(expression="1 / 0")

    assert str(exc_info.value) == "Division by zero"
