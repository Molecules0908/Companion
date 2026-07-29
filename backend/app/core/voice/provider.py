from typing import Protocol, runtime_checkable

from app.core.voice.models import (
    SpeechInput,
    SpeechOutput,
    SpeechRecognitionResult,
)


@runtime_checkable
class SpeechRecognitionProvider(Protocol):
    def recognize(
        self,
        speech_input: SpeechInput,
    ) -> SpeechRecognitionResult: ...


@runtime_checkable
class TextToSpeechProvider(Protocol):
    def speak(
        self,
        text: str,
    ) -> SpeechOutput: ...
