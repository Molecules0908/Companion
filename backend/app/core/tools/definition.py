from dataclasses import dataclass


@dataclass(frozen=True, kw_only=True)
class ToolDefinition:
    """Read-only metadata describing an available tool."""

    name: str
    description: str
    parameters: dict[str, object]

