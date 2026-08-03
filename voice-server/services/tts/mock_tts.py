from io import BytesIO
from typing import Any, Mapping
import wave


class MockTTSProvider:
    """Generate deterministic silence for end-to-end pipeline validation."""

    SAMPLE_RATE = 16_000
    DURATION_SECONDS = 0.1

    async def synthesize(
        self,
        text: str,
        voice_profile: Mapping[str, Any] | None = None,
        voice_style: Mapping[str, Any] | None = None,
    ) -> bytes:
        del voice_profile, voice_style
        if not isinstance(text, str) or not text.strip():
            raise ValueError("TTS text must be non-empty")

        frame_count = int(self.SAMPLE_RATE * self.DURATION_SECONDS)
        output = BytesIO()
        with wave.open(output, "wb") as wav:
            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(self.SAMPLE_RATE)
            wav.writeframes(b"\x00\x00" * frame_count)
        return output.getvalue()
