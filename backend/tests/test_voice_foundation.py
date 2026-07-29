from datetime import UTC
from uuid import UUID

import pytest

from app.core.voice import SpeechInput, SpeechOutput, SpeechRecognitionResult
from app.core.voice.provider import (
    SpeechRecognitionProvider,
    TextToSpeechProvider,
)
from app.modules.voice.mock_provider import MockVoiceProvider
from app.modules.voice.service import VoiceService
from app.modules.voice.state import AudioStatus, VoiceState


def test_mock_voice_provider_implements_both_provider_protocols():
    provider = MockVoiceProvider()

    assert isinstance(provider, SpeechRecognitionProvider)
    assert isinstance(provider, TextToSpeechProvider)


def test_mock_voice_provider_recognizes_with_input_association():
    provider = MockVoiceProvider(transcript="heard", confidence=0.8)
    speech_input = SpeechInput(audio=b"audio")

    result = provider.recognize(speech_input)

    assert result.input_id == speech_input.input_id
    assert result.text == "heard"
    assert result.confidence == 0.8
    assert UUID(result.result_id).version == 4
    assert result.created_at.tzinfo is UTC


def test_mock_voice_provider_creates_fresh_recognition_snapshots():
    provider = MockVoiceProvider()
    speech_input = SpeechInput(audio=b"audio")

    first = provider.recognize(speech_input)
    second = provider.recognize(speech_input)

    assert first.text == second.text
    assert first.confidence == second.confidence
    assert first.result_id != second.result_id


def test_mock_voice_provider_speaks_utf8_audio():
    provider = MockVoiceProvider()

    output = provider.speak("你好")

    assert output.text == "你好"
    assert output.audio == "你好".encode("utf-8")
    assert UUID(output.output_id).version == 4
    assert output.created_at.tzinfo is UTC


def test_mock_voice_provider_creates_fresh_output_snapshots():
    provider = MockVoiceProvider()

    first = provider.speak("reply")
    second = provider.speak("reply")

    assert first.audio == second.audio
    assert first.output_id != second.output_id


@pytest.mark.parametrize("confidence", [-0.01, 1.01])
def test_mock_voice_provider_rejects_invalid_confidence(confidence: float):
    with pytest.raises(
        ValueError,
        match="^Voice confidence must be between 0.0 and 1.0$",
    ):
        MockVoiceProvider(confidence=confidence)


def test_mock_voice_provider_supports_legacy_methods():
    provider = MockVoiceProvider(transcript="legacy")

    assert provider.transcribe(b"audio") == "legacy"
    assert provider.synthesize("你好") == "你好".encode("utf-8")


def test_voice_service_recommended_api_delegates_to_new_providers():
    class RecordingProvider:
        def __init__(self):
            self.speech_input: SpeechInput | None = None
            self.text: str | None = None

        def recognize(
            self,
            speech_input: SpeechInput,
        ) -> SpeechRecognitionResult:
            self.speech_input = speech_input
            return SpeechRecognitionResult(
                input_id=speech_input.input_id,
                text="recognized",
                confidence=0.9,
            )

        def speak(self, text: str) -> SpeechOutput:
            self.text = text
            return SpeechOutput(text=text, audio=b"spoken")

    provider = RecordingProvider()
    service = VoiceService(
        speech_recognition_provider=provider,
        text_to_speech_provider=provider,
    )

    result = service.recognize(b"audio")
    output = service.speak("reply")

    assert provider.speech_input is not None
    assert provider.speech_input.audio == b"audio"
    assert result.input_id == provider.speech_input.input_id
    assert result.text == "recognized"
    assert provider.text == "reply"
    assert output == SpeechOutput(
        text="reply",
        audio=b"spoken",
        output_id=output.output_id,
        created_at=output.created_at,
    )


def test_voice_service_new_api_restores_legacy_state_to_idle():
    state = VoiceState(
        is_listening=True,
        current_audio_status=AudioStatus.LISTENING,
    )
    provider = MockVoiceProvider()
    service = VoiceService(
        state=state,
        speech_recognition_provider=provider,
        text_to_speech_provider=provider,
    )

    service.recognize(b"audio")

    assert state.is_listening is False
    assert state.current_audio_status is AudioStatus.IDLE

    service.speak("reply")

    assert state.current_audio_status is AudioStatus.IDLE


@pytest.mark.parametrize("operation", ["recognize", "speak"])
def test_voice_service_new_api_propagates_provider_error_and_restores_state(
    operation: str,
):
    error = RuntimeError(f"{operation} failed")
    state = VoiceState(
        is_listening=True,
        current_audio_status=AudioStatus.LISTENING,
    )

    class FailingProvider:
        def recognize(
            self,
            speech_input: SpeechInput,
        ) -> SpeechRecognitionResult:
            raise error

        def speak(self, text: str) -> SpeechOutput:
            raise error

    provider = FailingProvider()
    service = VoiceService(
        state=state,
        speech_recognition_provider=provider,
        text_to_speech_provider=provider,
    )

    with pytest.raises(RuntimeError) as exc_info:
        if operation == "recognize":
            service.recognize(b"audio")
        else:
            service.speak("reply")

    assert exc_info.value is error
    assert state.current_audio_status is AudioStatus.IDLE
    if operation == "recognize":
        assert state.is_listening is False


def test_voice_service_adapts_legacy_providers_to_new_models():
    from app.modules.voice.asr import MockASR
    from app.modules.voice.tts import MockTTS

    state = VoiceState(
        is_listening=False,
        current_audio_status=AudioStatus.IDLE,
    )
    service = VoiceService(state, MockASR(transcript="legacy"), MockTTS())

    recognition = service.recognize(b"audio")
    output = service.speak("reply")

    assert recognition.text == "legacy"
    assert recognition.confidence == 1.0
    assert output.text == "reply"
    assert output.audio == b"reply"


def test_voice_service_legacy_methods_adapt_new_providers():
    provider = MockVoiceProvider(transcript="new")
    service = VoiceService(
        speech_recognition_provider=provider,
        text_to_speech_provider=provider,
    )

    assert service.transcribe(b"audio") == "new"
    assert service.synthesize("reply") == b"reply"
