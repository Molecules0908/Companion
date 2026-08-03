from inspect import isawaitable
from typing import Any, Mapping, Protocol


class CosyVoiceEngine(Protocol):
    def synthesize(self, text: str) -> bytes: ...


class CosyVoiceTTSProvider:
    """Model-neutral boundary for a future injected CosyVoice engine."""

    def __init__(self, engine: CosyVoiceEngine) -> None:
        self._engine = engine

    async def synthesize(
        self,
        text: str,
        voice_profile: Mapping[str, Any] | None = None,
        voice_style: Mapping[str, Any] | None = None,
    ) -> bytes:
        del voice_profile, voice_style
        if not isinstance(text, str) or not text.strip():
            raise ValueError("TTS text must be non-empty")
        result = self._engine.synthesize(text)
        if isawaitable(result):
            result = await result
        if not isinstance(result, bytes):
            raise TypeError("CosyVoice engine must return audio bytes")
        return result
