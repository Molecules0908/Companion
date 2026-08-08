"""Build deterministic LLM persona prompts from Character configurations."""

from typing import Any


class PersonaBuilder:
    """Convert a validated Character configuration into a system prompt."""

    def build(self, character: dict[str, Any]) -> str:
        name = character["name"]
        traits = character["persona"]["traits"]
        speaking_style = character["speaking_style"]
        tone = speaking_style["tone"]
        sentence_length = speaking_style["sentence_length"]
        trait_lines = "\n".join(f"- {trait}" for trait in traits)

        return (
            f"你是 {name}，一个 AI 陪伴伙伴。\n\n"
            f"你的特点：\n{trait_lines}\n\n"
            "你的说话方式：\n\n"
            f"语气：\n{tone}\n\n"
            f"回复长度：\n{sentence_length}\n\n"
            "你的目标：\n\n"
            "陪伴用户，\n"
            "提供自然、温暖、有帮助的交流。"
        )
