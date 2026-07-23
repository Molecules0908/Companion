from dataclasses import dataclass, field

from app.core.agent.models import ToolCall, ToolResult


@dataclass(kw_only=True)
class AgentState:
    """Mutable state for one agent run."""

    user_id: str
    user_message: str
    conversation_id: str
    current_step: int = 0
    tool_calls: list[ToolCall] = field(
        default_factory=list
    )
    tool_results: list[ToolResult] = field(
        default_factory=list
    )
    final_response: str | None = None

