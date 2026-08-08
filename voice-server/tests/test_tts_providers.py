from io import BytesIO
import wave

import pytest

from services.tts.base import TTSProvider
from services.tts.cosyvoice_tts import CosyVoiceTTSProvider
from services.tts.mock_tts import MockTTSProvider
from services.tts.errors import TTSSpeakerError


@pytest.mark.anyio
async def test_mock_tts_provider_generates_playable_pcm_wav() -> None:
    provider = MockTTSProvider()

    result = await provider.synthesize("hello Companion")
    audio = result.audio

    assert isinstance(provider, TTSProvider)
    assert audio[:4] == b"RIFF"
    assert audio[8:12] == b"WAVE"
    with wave.open(BytesIO(audio), "rb") as wav:
        assert wav.getnchannels() == 1
        assert wav.getsampwidth() == 2
        assert wav.getframerate() == 16_000
        assert wav.getnframes() > 0


@pytest.mark.anyio
async def test_mock_tts_accepts_provider_neutral_voice_configuration() -> None:
    result = await MockTTSProvider().synthesize(
        "hello",
        {"voice_id": "v1"},
        {"tone": "warm", "speaking_rate": 0.5},
    )
    assert result.audio.startswith(b"RIFF")
    assert result.provider == "mock"


@pytest.mark.anyio
async def test_mock_tts_provider_rejects_blank_text() -> None:
    with pytest.raises(ValueError, match="non-empty"):
        await MockTTSProvider().synthesize("   ")


@pytest.mark.anyio
async def test_cosyvoice_provider_delegates_to_injected_engine() -> None:
    class Engine:
        sample_rate = 24000

        def synthesize(self, text, speaker_id) -> bytes:
            assert text == "hello"
            assert speaker_id == "request-speaker"
            return b"RIFFfuture-WAVE"

    provider = CosyVoiceTTSProvider(Engine(), default_speaker_id="default-speaker")

    result = await provider.synthesize(
        "hello",
        {"speaker_id": "request-speaker"},
        {"speaking_rate": 0.7},
    )
    assert result.audio == b"RIFFfuture-WAVE"
    assert result.sample_rate == 24000


@pytest.mark.anyio
async def test_cosyvoice_provider_requires_a_speaker():
    class Engine:
        sample_rate = 24000

        def synthesize(self, text, speaker_id):
            raise AssertionError("must not be called")

    with pytest.raises(TTSSpeakerError, match="speaker"):
        await CosyVoiceTTSProvider(Engine()).synthesize("hello")
