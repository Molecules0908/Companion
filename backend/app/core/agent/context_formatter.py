import json
from app.core.companion import CompanionProfile
from app.modules.personality.adapter import LegacyPersonalityAdapter
from app.modules.personality.context import PersonalityContext
from app.modules.personality.context import PersonalityContextBuilder
from app.modules.personality.profile import PersonalityProfile
from app.modules.relationship.context import RelationshipContext
from app.modules.emotion.context import EmotionContext

from app.core.agent.context import AgentContext


def build_prompt_context(
    context: AgentContext,
) -> str:
    """Format agent context in a stable section order."""

    personality = _format_personality(context.personality)
    relationship = _format_relationship(context.relationship)
    emotion = _format_emotion(context.emotion)
    user_emotion_section = _format_user_emotion(context)
    memory_section = (
        "User Memory:\n"
        + "\n".join(
            f"- {memory}"
            for memory in context.memories
        )
        + "\n\n"
        if context.memories
        else "Memories:\n\n"
    )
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
    conversation_history = _format_conversation_history(
        context
    )
    conversation_section = (
        f"Recent Conversation:\n"
        f"{conversation_history}\n\n"
        if conversation_history
        else ""
    )
    knowledge_section = _format_knowledge(context)
    user_heading = (
        "Current User"
        if conversation_history
        else "User Message"
    )
    relationship_section = (
        f"Relationship:\n{relationship}\n\n"
        if relationship
        else ""
    )

    return (
        f"Personality:\n{personality}\n"
        f"{relationship_section}"
        f"Emotion:\n{emotion}\n\n"
        f"{user_emotion_section}"
        f"{memory_section}"
        f"{conversation_section}"
        f"{knowledge_section}"
        f"Current Tasks:\n{tasks}\n"
        f"{task_availability}\n"
        f"Available Tools:\n{tools}\n"
        f"{availability}\n"
        f"Tool Observations:\n{observations}\n\n"
        f"{user_heading}:\n{context.message}\n"
        f"User ID: {context.user_id}\n"
        f"Conversation ID: {context.conversation_id}\n\n"
        "Return plain text for a final answer, or a JSON "
        "object with call_id, tool_name, and arguments "
        "for a tool call."
    )


def _format_knowledge(
    context: AgentContext,
) -> str:
    if not context.knowledge_context:
        return ""

    chunks = "\n\n".join(
        (
            f"Source: {knowledge_chunk.source}\n"
            f"Content:\n{knowledge_chunk.content}"
        )
        for knowledge_chunk in context.knowledge_context
    )
    return f"Relevant Knowledge:\n{chunks}\n\n"


def _format_user_emotion(
    context: AgentContext,
) -> str:
    if context.emotion_state is None:
        return ""

    return (
        "Current User Emotion:\n"
        f"Emotion: {context.emotion_state.emotion}\n"
        f"Intensity: {context.emotion_state.intensity}\n\n"
    )


def _format_conversation_history(
    context: AgentContext,
) -> str:
    labels = {
        "user": "User",
        "assistant": "Assistant",
    }
    return "\n\n".join(
        f"{labels[message.role]}:\n{message.content}"
        for message in context.conversation_history
    )


def _format_personality(
    personality: object | None,
) -> str:
    if personality is None:
        return ""

    personality = _normalize_personality_context(personality)

    rules = "\n".join(f"- {rule}" for rule in personality.behavior_rules)
    preferences = "\n".join(
        f"- {preference}" for preference in personality.preferences
    )
    traits = personality.traits
    style = personality.speaking_style
    return (
        f"Name: {personality.name}\n"
        f"Identity:\n{personality.identity}\n"
        f"Personality: {personality.description}\n"
        f"Traits: {personality.description}\n"
        f"Trait Levels:\n"
        f"- Warmth: {traits.warmth}\n"
        f"- Humor: {traits.humor}\n"
        f"- Curiosity: {traits.curiosity}\n"
        f"- Patience: {traits.patience}\n"
        f"- Formality: {traits.formality}\n"
        f"Speaking Style: {style.tone}\n"
        f"Style: {style.tone}\n"
        f"- Response Length: {style.response_length}\n"
        f"- Emoji Usage: {style.emoji_usage}\n"
        f"- Formality: {style.formality}\n"
        f"Behavior Rules:\n{rules}\n"
        f"Preferences:\n{preferences}"
    )


def _normalize_personality_context(
    personality: object,
) -> PersonalityContext:
    """Normalize supported compatibility inputs at the context boundary."""

    if isinstance(personality, PersonalityContext):
        return personality
    if isinstance(personality, CompanionProfile):
        return PersonalityContextBuilder().build(personality)

    legacy = PersonalityProfile(
        name=str(getattr(personality, "name")),
        style=str(getattr(personality, "style")),
        traits=list(getattr(personality, "traits")),
    )
    profile = LegacyPersonalityAdapter().to_companion_profile(legacy)
    return PersonalityContextBuilder().build(profile)


def _format_emotion(
    emotion: object | None,
) -> str:
    if emotion is None:
        return ""

    if isinstance(emotion, EmotionContext):
        return (
            f"Dominant Emotion: {emotion.dominant_emotion}\n"
            f"Valence: {emotion.valence}\n"
            f"Arousal: {emotion.arousal}\n"
            f"Intensity: {emotion.intensity}"
        )

    if all(
        hasattr(emotion, attribute)
        for attribute in ("current", "intensity")
    ):
        return (
            f"Current emotion: {getattr(emotion, 'current')}\n"
            f"Intensity: {getattr(emotion, 'intensity')}"
        )

    return str(emotion)


def _format_relationship(
    relationship: RelationshipContext | None,
) -> str:
    if relationship is None:
        return ""
    last_interaction = (
        relationship.last_interaction_time.isoformat()
        if relationship.last_interaction_time is not None
        else "none"
    )
    return (
        f"Familiarity: {relationship.familiarity}\n"
        f"Trust: {relationship.trust}\n"
        f"Affection: {relationship.affection}\n"
        f"Interaction Count: {relationship.interaction_count}\n"
        f"Last Interaction: {last_interaction}"
    )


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
