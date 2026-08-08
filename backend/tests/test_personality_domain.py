from dataclasses import FrozenInstanceError, asdict

import pytest

from app.core.companion import AvatarReference, CompanionProfile, VoiceReference
from app.core.companion.personality import PersonalityTraits, SpeakingStyle
from app.modules.personality.context import PersonalityContextBuilder


def test_personality_traits_have_stable_defaults_and_are_frozen() -> None:
    traits = PersonalityTraits()

    assert traits == PersonalityTraits(
        warmth=0.8,
        humor=0.4,
        curiosity=0.7,
        patience=0.8,
        formality=0.3,
    )
    with pytest.raises(FrozenInstanceError):
        traits.warmth = 0.1


@pytest.mark.parametrize("field", [
    "warmth", "humor", "curiosity", "patience", "formality",
])
@pytest.mark.parametrize("value", [-0.1, 1.1, True, "high"])
def test_personality_traits_reject_invalid_ranges_and_types(field, value) -> None:
    with pytest.raises((TypeError, ValueError), match=field):
        PersonalityTraits(**{field: value})


def test_speaking_style_defaults_validate_and_serialize() -> None:
    style = SpeakingStyle()

    assert asdict(style) == {
        "tone": "friendly",
        "response_length": "medium",
        "emoji_usage": "low",
        "formality": 0.3,
    }
    with pytest.raises(ValueError, match="response_length"):
        SpeakingStyle(response_length="essay")
    with pytest.raises(ValueError, match="emoji_usage"):
        SpeakingStyle(emoji_usage="constant")


def test_companion_profile_extends_old_data_with_immutable_defaults() -> None:
    profile = CompanionProfile(
        name="Companion",
        personality="patient, friendly",
        speaking_style="warm",
    )

    assert profile.identity == "温暖可靠的 AI 伙伴"
    assert profile.traits == PersonalityTraits()
    assert profile.style == SpeakingStyle(tone="warm")
    assert profile.behavior_rules == ()
    assert profile.preferences == ()
    with pytest.raises(FrozenInstanceError):
        profile.identity = "changed"


def test_companion_profile_freezes_collection_inputs() -> None:
    profile = CompanionProfile(
        name="Companion",
        personality="friendly",
        speaking_style="warm",
        behavior_rules=["Be honest"],
        preferences=["concise answers"],
    )

    assert profile.behavior_rules == ("Be honest",)
    assert profile.preferences == ("concise answers",)


def test_personality_context_builder_preserves_identity_references() -> None:
    voice_reference = VoiceReference(
        voice_id="test_voice",
        provider="cosyvoice",
    )
    avatar_reference = AvatarReference(avatar_id="momo")
    profile = CompanionProfile(
        name="Momo",
        personality="warm",
        speaking_style="friendly",
        voice_reference=voice_reference,
        avatar_reference=avatar_reference,
    )

    context = PersonalityContextBuilder().build(profile)

    assert context.voice_reference is voice_reference
    assert context.avatar_reference is avatar_reference
