from abc import ABC, abstractmethod


class ASRProvider(ABC):
    """Convert audio bytes into text."""

    @abstractmethod
    def transcribe(
        self,
        audio: bytes,
    ) -> str:
        """Transcribe audio into text."""


class MockASR(ASRProvider):
    """Deterministic ASR implementation for Voice Layer v0.1."""

    def __init__(
        self,
        transcript: str = "mock transcript",
    ):
        self.transcript = transcript

    def transcribe(
        self,
        audio: bytes,
    ) -> str:
        return self.transcript
