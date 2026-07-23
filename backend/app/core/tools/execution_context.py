from contextvars import ContextVar, Token
from dataclasses import dataclass


@dataclass(frozen=True, kw_only=True)
class ToolExecutionContext:
    """System-owned context available during tool execution."""

    user_id: str


_current_context: ContextVar[
    ToolExecutionContext | None
] = ContextVar(
    "tool_execution_context",
    default=None,
)


def bind_tool_execution_context(
    context: ToolExecutionContext,
) -> Token[ToolExecutionContext | None]:
    return _current_context.set(context)


def get_tool_execution_context(
) -> ToolExecutionContext | None:
    return _current_context.get()


def reset_tool_execution_context(
    token: Token[ToolExecutionContext | None],
) -> None:
    _current_context.reset(token)
