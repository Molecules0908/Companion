from app.core.voice.models import (
    SpeechInput,
    SpeechOutput,
    SpeechRecognitionResult,
)


class MockVoiceProvider:
    def __init__(
        self,
        transcript: str = "mock transcript",
        confidence: float = 1.0,
    ):
        if not 0.0 <= confidence <= 1.0:
            raise ValueError(
                "Voice confidence must be between 0.0 and 1.0"
            )
        self.transcript = transcript
        self.confidence = confidence

    def recognize(
        self,
        speech_input: SpeechInput,
    ) -> SpeechRecognitionResult:
        return SpeechRecognitionResult(
            input_id=speech_input.input_id,
            text=self.transcript,
            confidence=self.confidence,
        )

    def speak(
        self,
        text: str,
    ) -> SpeechOutput:
        return SpeechOutput(
            text=text,
            audio=text.encode("utf-8"),
        )

    def transcribe(
        self,
        audio: bytes,
    ) -> str:
        return self.transcript

    def synthesize(
        self,
        text: str,
    ) -> bytes:
        return text.encode("utf-8")
