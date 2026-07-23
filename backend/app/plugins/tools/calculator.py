import ast
import operator
from collections.abc import Callable

from app.core.tools.tool import Tool


BinaryOperation = Callable[[int | float, int | float], int | float]
UnaryOperation = Callable[[int | float], int | float]


class CalculatorTool(Tool):
    """Safely evaluate basic mathematical expressions."""

    _binary_operations: dict[type[ast.operator], BinaryOperation] = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv,
    }
    _unary_operations: dict[type[ast.unaryop], UnaryOperation] = {
        ast.UAdd: operator.pos,
        ast.USub: operator.neg,
    }

    @property
    def name(self) -> str:
        return "calculator"

    @property
    def description(self) -> str:
        return "Calculate mathematical expressions."

    @property
    def parameters(self) -> dict[str, object]:
        return {
            "type": "object",
            "properties": {
                "expression": {
                    "type": "string",
                },
            },
            "required": ["expression"],
            "additionalProperties": False,
        }

    async def execute(
        self,
        **arguments: object,
    ) -> object:
        expression = arguments.get("expression")
        if not isinstance(expression, str):
            raise ValueError(
                "Invalid mathematical expression"
            )

        try:
            tree = ast.parse(expression, mode="eval")
            result = self._evaluate(tree.body)
        except ZeroDivisionError:
            raise ValueError("Division by zero") from None
        except (SyntaxError, TypeError, ValueError):
            raise ValueError(
                "Invalid mathematical expression"
            ) from None

        return str(result)

    def _evaluate(
        self,
        node: ast.AST,
    ) -> int | float:
        if (
            isinstance(node, ast.Constant)
            and isinstance(node.value, (int, float))
            and not isinstance(node.value, bool)
        ):
            return node.value

        if isinstance(node, ast.BinOp):
            operation = self._binary_operations.get(
                type(node.op)
            )
            if operation is None:
                raise ValueError
            return operation(
                self._evaluate(node.left),
                self._evaluate(node.right),
            )

        if isinstance(node, ast.UnaryOp):
            operation = self._unary_operations.get(
                type(node.op)
            )
            if operation is None:
                raise ValueError
            return operation(self._evaluate(node.operand))

        raise ValueError

