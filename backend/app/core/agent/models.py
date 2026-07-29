from dataclasses import dataclass
from typing import TypeAlias


@dataclass(frozen=True, kw_only=True)
class ToolCall:
    """A tool action selected by agent reasoning."""

    call_id: str
    tool_name: str
    arguments: dict[str, object]


@dataclass(frozen=True, kw_only=True)
class ToolResult:
    """The observation produced by a tool call."""

    call_id: str
    tool_name: str
    result: object | None = None
    error: str | None = None


@dataclass(frozen=True, kw_only=True)
class FinalAnswer:
    """The final response selected by agent reasoning."""

    response: str


AgentDecision: TypeAlias = ToolCall | FinalAnswer
