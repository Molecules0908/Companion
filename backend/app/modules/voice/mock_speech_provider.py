from app.core.voice.models import (
    SpeechInput,
    SpeechOutput,
    SpeechRecognitionResult,
)


class MockSpeechProvider:
    """Configurable ASR/TTS provider for pipeline tests."""

    def __init__(
        self,
        transcript: str = "mock transcript",
        confidence: float = 1.0,
        speech_audio: bytes = b"mock speech",
        *,
        recognize_error: Exception | None = None,
        speak_error: Exception | None = None,
    ) -> None:
        if not 0.0 <= confidence <= 1.0:
            raise ValueError(
                "Voice confidence must be between 0.0 and 1.0"
            )
        self.transcript = transcript
        self.confidence = confidence
        self.speech_audio = speech_audio
        self.recognize_error = recognize_error
        self.speak_error = speak_error
        self.speech_inputs: list[SpeechInput] = []
        self.spoken_texts: list[str] = []

    def recognize(
        self,
        speech_input: SpeechInput,
    ) -> SpeechRecognitionResult:
        self.speech_inputs.append(speech_input)
        if self.recognize_error is not None:
            raise self.recognize_error
        return SpeechRecognitionResult(
            input_id=speech_input.input_id,
            text=self.transcript,
            confidence=self.confidence,
        )

    def speak(self, text: str) -> SpeechOutput:
        self.spoken_texts.append(text)
        if self.speak_error is not None:
            raise self.speak_error
        return SpeechOutput(
            text=text,
            audio=self.speech_audio,
        )

    def transcribe(self, audio: bytes) -> str:
        if self.recognize_error is not None:
            raise self.recognize_error
        return self.transcript

    def synthesize(self, text: str) -> bytes:
        if self.speak_error is not None:
            raise self.speak_error
        return self.speech_audio
