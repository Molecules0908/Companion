from abc import ABC, abstractmethod


class TTSProvider(ABC):
    """Convert text into audio bytes."""

    @abstractmethod
    def synthesize(
        self,
        text: str,
    ) -> bytes:
        """Synthesize text into audio bytes."""


class MockTTS(TTSProvider):
    """Deterministic TTS implementation for Voice Layer v0.1."""

    def synthesize(
        self,
        text: str,
    ) -> bytes:
        return text.encode("utf-8")
