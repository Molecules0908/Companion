from dataclasses import FrozenInstanceError

import pytest

from services.tts.models import AudioResult


def test_audio_result_is_frozen_and_validates_wav_contract():
    result = AudioResult(
        audio=b"RIFFdata",
        media_type="audio/wav",
        sample_rate=16000,
        provider="mock",
    )

    assert result.audio == b"RIFFdata"
    with pytest.raises(FrozenInstanceError):
        result.audio = b"changed"  # type: ignore[misc]


@pytest.mark.parametrize(
    ("audio", "sample_rate"),
    [(b"", 16000), (b"RIFF", 0), (b"RIFF", True)],
)
def test_audio_result_rejects_invalid_payload(audio, sample_rate):
    with pytest.raises((TypeError, ValueError)):
        AudioResult(
            audio=audio,
            media_type="audio/wav",
            sample_rate=sample_rate,
            provider="mock",
        )
