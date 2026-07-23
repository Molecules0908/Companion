from dataclasses import dataclass, field

from app.core.agent.models import ToolResult
from app.core.tools.definition import ToolDefinition
from app.core.task.models import Task


@dataclass(frozen=True, kw_only=True)
class AgentContext:
    """Data required to produce one agent decision."""

    user_id: str
    conversation_id: str
    message: str
    memories: list[str]
    personality: object | None
    emotion: object | None
    tools: list[ToolDefinition]
    observations: list[ToolResult]
    tasks: list[Task] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not all(
            isinstance(tool, ToolDefinition)
            for tool in self.tools
        ):
            raise TypeError(
                "AgentContext tools must contain "
                "ToolDefinition values"
            )
