from dataclasses import FrozenInstanceError
from types import MappingProxyType

import pytest

from app.core.voice import (
    AudioResult,
    VoiceContext,
    VoiceProfile,
    VoiceProvider,
    VoiceStyle,
)


def test_voice_profile_is_frozen_and_freezes_style_config():
    profile = VoiceProfile(
        voice_id="companion-default",
        name="Companion",
        provider_type="mock",
        language="zh-CN",
        speaker_id="speaker-1",
        style_config={"tone": "warm"},
    )

    assert profile.style_config == {"tone": "warm"}
    assert isinstance(profile.style_config, MappingProxyType)
    with pytest.raises(FrozenInstanceError):
        profile.name = "changed"  # type: ignore[misc]
    with pytest.raises(TypeError):
        profile.style_config["tone"] = "cold"  # type: ignore[index]


def test_voice_profile_deeply_freezes_style_config_and_returns_safe_copy():
    source = {"provider": {"tags": ["warm"]}}
    profile = VoiceProfile(
        voice_id="v1",
        name="Companion",
        provider_type="mock",
        language="zh-CN",
        style_config=source,
    )

    source["provider"]["tags"].append("changed")
    payload = profile.to_dict()
    payload["style_config"]["provider"]["tags"].append("transport-change")

    assert profile.style_config["provider"]["tags"] == ("warm",)


@pytest.mark.parametrize("field", ["speaking_rate", "pitch", "emotion_strength"])
def test_voice_style_rejects_values_outside_normalized_range(field):
    values = {"speaking_rate": 0.5, "pitch": 0.5, "emotion_strength": 0.5}
    values[field] = 1.01
    with pytest.raises(ValueError, match=field):
        VoiceStyle(**values)


def test_voice_context_serializes_to_transport_shape():
    context = VoiceContext(
        profile=VoiceProfile.default(),
        style=VoiceStyle(tone="warm"),
    )

    payload = context.to_dict()

    assert payload["profile"]["voice_id"] == "default"
    assert payload["style"]["tone"] == "warm"
    assert payload["style"]["speaking_rate"] == 0.5


def test_audio_result_validates_audio_and_media_type():
    result = AudioResult(audio=b"RIFF", media_type="audio/wav", provider_type="mock")
    assert result.audio == b"RIFF"
    with pytest.raises(ValueError, match="audio"):
        AudioResult(audio=b"", media_type="audio/wav", provider_type="mock")


def test_voice_provider_contract_is_replaceable():
    class Provider:
        def synthesize(self, text, voice_profile, voice_style):
            return AudioResult(
                audio=b"RIFF", media_type="audio/wav", provider_type="test"
            )

    assert isinstance(Provider(), VoiceProvider)
