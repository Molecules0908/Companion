from typing import Any, Mapping, Protocol, runtime_checkable

from services.tts.models import AudioResult


@runtime_checkable
class TTSProvider(Protocol):
    """Replaceable text-to-speech provider contract."""

    async def synthesize(
        self,
        text: str,
        voice_profile: Mapping[str, Any] | None = None,
        voice_style: Mapping[str, Any] | None = None,
    ) -> AudioResult: ...
