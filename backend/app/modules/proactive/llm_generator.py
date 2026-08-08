from pathlib import Path

from app.core.llm.models import LLMResponse
from app.core.llm.provider import LLMProvider
from app.modules.proactive.context import ProactiveContext


class LLMProactiveGenerator:
    """Generate one proactive message with an existing async LLM provider."""

    def __init__(self, llm: LLMProvider) -> None:
        self.llm = llm
        self.template = (
            Path(__file__).parent / "prompts" / "proactive.txt"
        ).read_text(encoding="utf-8").strip("\n")

    async def generate(self, context: ProactiveContext) -> str:
        response = await self.llm.generate(self._build_prompt(context))
        if isinstance(response, str):
            return response
        if isinstance(response, LLMResponse):
            return response.content
        raise TypeError("LLM provider must return text or LLMResponse")

    def _build_prompt(self, context: ProactiveContext) -> str:
        personality = context.personality
        traits = personality.traits
        style = personality.speaking_style
        memories = "\n".join(
            f"- {memory}" for memory in context.relevant_memories
        ) or "- none"
        relationship = context.relationship
        relationship_text = (
            "none"
            if relationship is None
            else (
                f"familiarity={relationship.familiarity}, "
                f"trust={relationship.trust}, "
                f"affection={relationship.affection}, "
                f"interaction_count={relationship.interaction_count}"
            )
        )
        emotion = context.emotion
        emotion_text = (
            "none"
            if emotion is None
            else (
                f"dominant_emotion={emotion.dominant_emotion}, "
                f"valence={emotion.valence}, "
                f"arousal={emotion.arousal}, "
                f"intensity={emotion.intensity}"
            )
        )
        traits_text = (
            f"warmth={traits.warmth}, humor={traits.humor}, "
            f"curiosity={traits.curiosity}, patience={traits.patience}, "
            f"formality={traits.formality}"
        )
        style_text = (
            f"tone={style.tone}, response_length={style.response_length}, "
            f"emoji_usage={style.emoji_usage}, formality={style.formality}"
        )
        return self.template.format(
            name=context.identity.profile.name,
            identity=context.identity.profile.identity,
            trigger_reason=(
                context.trigger.reason_code or context.trigger.reason
            ),
            memories=memories,
            relationship=relationship_text,
            emotion=emotion_text,
            personality=personality.description,
            traits=traits_text,
            speaking_style=style_text,
        )
