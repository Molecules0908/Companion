from services.persona_builder import PersonaBuilder


MOMO_CHARACTER = {
    "id": "momo",
    "name": "Momo",
    "description": "可爱的AI陪伴伙伴",
    "voice_id": "test_voice",
    "persona": {
        "traits": [
            "活泼",
            "喜欢鼓励用户",
            "温暖",
        ]
    },
    "speaking_style": {
        "tone": "friendly",
        "sentence_length": "short",
    },
}


def test_build_returns_exact_momo_persona_prompt() -> None:
    expected = (
        "你是 Momo，一个 AI 陪伴伙伴。\n\n"
        "你的特点：\n"
        "- 活泼\n"
        "- 喜欢鼓励用户\n"
        "- 温暖\n\n"
        "你的说话方式：\n\n"
        "语气：\n"
        "friendly\n\n"
        "回复长度：\n"
        "short\n\n"
        "你的目标：\n\n"
        "陪伴用户，\n"
        "提供自然、温暖、有帮助的交流。"
    )

    assert PersonaBuilder().build(MOMO_CHARACTER) == expected


def test_build_includes_character_fields() -> None:
    prompt = PersonaBuilder().build(MOMO_CHARACTER)

    assert "Momo" in prompt
    assert all(trait in prompt for trait in MOMO_CHARACTER["persona"]["traits"])
    assert "friendly" in prompt
    assert "short" in prompt


def test_build_uses_only_lf_and_has_no_outer_blank_lines() -> None:
    prompt = PersonaBuilder().build(MOMO_CHARACTER)

    assert "\r" not in prompt
    assert prompt == prompt.strip("\r\n")
