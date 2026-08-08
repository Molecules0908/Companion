from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class AudioResult:
    audio: bytes
    media_type: str
    sample_rate: int
    provider: str

    def __post_init__(self) -> None:
        if not isinstance(self.audio, bytes) or not self.audio:
            raise ValueError("TTS audio must be non-empty bytes")
        if not isinstance(self.media_type, str) or not self.media_type.strip():
            raise ValueError("TTS media type must be non-empty text")
        if (
            isinstance(self.sample_rate, bool)
            or not isinstance(self.sample_rate, int)
            or self.sample_rate <= 0
        ):
            raise ValueError("TTS sample rate must be a positive integer")
        if not isinstance(self.provider, str) or not self.provider.strip():
            raise ValueError("TTS provider must be non-empty text")
