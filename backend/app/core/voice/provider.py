from typing import Protocol, runtime_checkable

from app.core.voice.models import (
    AudioResult,
    SpeechInput,
    SpeechOutput,
    SpeechRecognitionResult,
    VoiceProfile,
    VoiceStyle,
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


@runtime_checkable
class VoiceProvider(Protocol):
    """Provider-neutral Real Voice synthesis boundary."""

    def synthesize(
        self,
        text: str,
        voice_profile: VoiceProfile,
        voice_style: VoiceStyle,
    ) -> AudioResult: ...
