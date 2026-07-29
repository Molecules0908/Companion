import json
from uuid import uuid4

from app.core.agent.models import (
    AgentDecision,
    FinalAnswer,
    ToolCall,
)


def parse_agent_decision(
    output: str,
) -> AgentDecision:
    """Convert minimal LLM output into an agent decision."""

    try:
        value = json.loads(output)
    except json.JSONDecodeError:
        return FinalAnswer(response=output)

    if not isinstance(value, dict):
        return FinalAnswer(response=output)

    call_id = value.get("call_id")
    tool_name = value.get("tool_name")
    arguments = value.get("arguments")

    if call_id is None:
        call_id = str(uuid4())

    if (
        isinstance(call_id, str)
        and isinstance(tool_name, str)
        and isinstance(arguments, dict)
    ):
        return ToolCall(
            call_id=call_id,
            tool_name=tool_name,
            arguments=arguments,
        )

    return FinalAnswer(response=output)
