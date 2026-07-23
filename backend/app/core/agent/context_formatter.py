import json

from app.core.agent.context import AgentContext


def build_prompt_context(
    context: AgentContext,
) -> str:
    """Format agent context in a stable section order."""

    personality = _format_personality(context.personality)
    emotion = _format_emotion(context.emotion)
    memories = "\n".join(context.memories)
    tasks = _format_tasks(context)
    tools = _format_tools(context)
    observations = "\n".join(
        (
            f"call_id={observation.call_id}, "
            f"tool_name={observation.tool_name}, "
            f"result={observation.result}, "
            f"error={observation.error}"
        )
        for observation in context.observations
    )
    availability = (
        "No tools are currently available.\n"
        if not context.tools
        else ""
    )
    task_availability = (
        "No active tasks.\n"
        if not context.tasks
        else ""
    )

    return (
        f"Personality:\n{personality}\n"
        f"Emotion:\n{emotion}\n\n"
        f"Memories:\n{memories}\n\n"
        f"Current Tasks:\n{tasks}\n"
        f"{task_availability}\n"
        f"Available Tools:\n{tools}\n"
        f"{availability}\n"
        f"Tool Observations:\n{observations}\n\n"
        f"User Message:\n{context.message}\n"
        f"User ID: {context.user_id}\n"
        f"Conversation ID: {context.conversation_id}\n\n"
        "Return plain text for a final answer, or a JSON "
        "object with call_id, tool_name, and arguments "
        "for a tool call."
    )


def _format_personality(
    personality: object | None,
) -> str:
    if personality is None:
        return ""

    if all(
        hasattr(personality, attribute)
        for attribute in ("name", "style", "traits")
    ):
        traits = getattr(personality, "traits")
        return (
            f"Name: {getattr(personality, 'name')}\n"
            f"Style: {getattr(personality, 'style')}\n"
            f"Traits: {', '.join(traits)}"
        )

    return str(personality)


def _format_emotion(
    emotion: object | None,
) -> str:
    if emotion is None:
        return ""

    if all(
        hasattr(emotion, attribute)
        for attribute in ("current", "intensity")
    ):
        return (
            f"Current emotion: {getattr(emotion, 'current')}\n"
            f"Intensity: {getattr(emotion, 'intensity')}"
        )

    return str(emotion)


def _format_tools(
    context: AgentContext,
) -> str:
    values = [
        {
            "name": tool.name,
            "description": tool.description,
            "parameters": tool.parameters,
        }
        for tool in context.tools
    ]

    return json.dumps(
        values,
        ensure_ascii=False,
        indent=2,
        sort_keys=True,
    )


def _format_tasks(
    context: AgentContext,
) -> str:
    values = [
        {
            "task_id": task.task_id,
            "title": task.title,
            "status": task.status.value,
        }
        for task in context.tasks
    ]

    return json.dumps(
        values,
        ensure_ascii=False,
        indent=2,
        sort_keys=True,
    )
