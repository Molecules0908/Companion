from io import BytesIO
import wave

import pytest

from services.tts.base import TTSProvider
from services.tts.cosyvoice_tts import CosyVoiceTTSProvider
from services.tts.mock_tts import MockTTSProvider


@pytest.mark.anyio
async def test_mock_tts_provider_generates_playable_pcm_wav() -> None:
    provider = MockTTSProvider()

    audio = await provider.synthesize("hello Companion")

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
    audio = await MockTTSProvider().synthesize(
        "hello",
        {"voice_id": "v1"},
        {"tone": "warm", "speaking_rate": 0.5},
    )
    assert audio.startswith(b"RIFF")


@pytest.mark.anyio
async def test_mock_tts_provider_rejects_blank_text() -> None:
    with pytest.raises(ValueError, match="non-empty"):
        await MockTTSProvider().synthesize("   ")


@pytest.mark.anyio
async def test_cosyvoice_provider_delegates_to_injected_engine() -> None:
    class Engine:
        def synthesize(self, text: str) -> bytes:
            assert text == "hello"
            return b"RIFFfuture-WAVE"

    provider = CosyVoiceTTSProvider(Engine())

    assert await provider.synthesize("hello") == b"RIFFfuture-WAVE"
