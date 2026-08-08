from inspect import isawaitable
from typing import Any, Mapping, Protocol

from services.tts.models import AudioResult


class CosyVoiceEngine(Protocol):
    sample_rate: int

    def synthesize(
        self,
        text: str,
        speaker_id: str,
    ) -> bytes: ...


class CosyVoiceTTSProvider:
    """Model-neutral boundary for a future injected CosyVoice engine."""

    def __init__(
        self,
        engine: CosyVoiceEngine,
        default_speaker_id: str | None = None,
    ) -> None:
        self._engine = engine
        self._default_speaker_id = default_speaker_id

    @property
    def engine(self) -> CosyVoiceEngine:
        return self._engine

    async def synthesize(
        self,
        text: str,
        voice_profile: Mapping[str, Any] | None = None,
        voice_style: Mapping[str, Any] | None = None,
    ) -> AudioResult:
        if not isinstance(text, str) or not text.strip():
            raise ValueError("TTS text must be non-empty")
        request_speaker = (
            voice_profile.get("speaker_id")
            if voice_profile is not None
            else None
        )
        speaker_id = request_speaker or self._default_speaker_id
        if not isinstance(speaker_id, str) or not speaker_id.strip():
            from services.tts.errors import TTSSpeakerError

            raise TTSSpeakerError("CosyVoice SFT speaker is required")
        result = self._engine.synthesize(text.strip(), speaker_id.strip())
        if isawaitable(result):
            result = await result
        if not isinstance(result, bytes):
            raise TypeError("CosyVoice engine must return audio bytes")
        return AudioResult(
            audio=result,
            media_type="audio/wav",
            sample_rate=getattr(self._engine, "sample_rate", 16000),
            provider="cosyvoice",
        )
