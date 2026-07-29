from uuid import UUID

import pytest

from app.core.voice import SpeechInput
from app.core.voice.provider import (
    SpeechRecognitionProvider,
    TextToSpeechProvider,
)
from app.modules.voice.mock_speech_provider import (
    MockSpeechProvider,
)


def test_mock_speech_provider_implements_core_protocols():
    provider = MockSpeechProvider()

    assert isinstance(provider, SpeechRecognitionProvider)
    assert isinstance(provider, TextToSpeechProvider)


def test_mock_speech_provider_returns_configured_results():
    provider = MockSpeechProvider(
        transcript="recognized",
        confidence=0.75,
        speech_audio=b"fixed speech",
    )
    speech_input = SpeechInput(
        audio=b"input",
        user_id="user-1",
        format="audio/wav",
    )

    recognition = provider.recognize(speech_input)
    output = provider.speak("agent reply")

    assert recognition.input_id == speech_input.input_id
    assert recognition.text == "recognized"
    assert recognition.confidence == 0.75
    assert output.text == "agent reply"
    assert output.audio == b"fixed speech"
    assert provider.speech_inputs == [speech_input]
    assert provider.spoken_texts == ["agent reply"]


def test_mock_speech_provider_creates_fresh_snapshots():
    provider = MockSpeechProvider()
    speech_input = SpeechInput(audio=b"input")

    first_result = provider.recognize(speech_input)
    second_result = provider.recognize(speech_input)
    first_output = provider.speak("reply")
    second_output = provider.speak("reply")

    assert first_result.result_id != second_result.result_id
    assert first_output.output_id != second_output.output_id
    assert UUID(first_result.result_id).version == 4
    assert UUID(first_output.output_id).version == 4


@pytest.mark.parametrize("confidence", [-0.01, 1.01])
def test_mock_speech_provider_rejects_invalid_confidence(
    confidence,
):
    with pytest.raises(
        ValueError,
        match="Voice confidence must be between 0.0 and 1.0",
    ):
        MockSpeechProvider(confidence=confidence)


def test_mock_speech_provider_propagates_recognition_error():
    error = RuntimeError("recognize failed")
    provider = MockSpeechProvider(recognize_error=error)
    speech_input = SpeechInput(audio=b"input")

    with pytest.raises(RuntimeError) as exc_info:
        provider.recognize(speech_input)

    assert exc_info.value is error
    assert provider.speech_inputs == [speech_input]


def test_mock_speech_provider_propagates_speech_error():
    error = RuntimeError("speak failed")
    provider = MockSpeechProvider(speak_error=error)

    with pytest.raises(RuntimeError) as exc_info:
        provider.speak("reply")

    assert exc_info.value is error
    assert provider.spoken_texts == ["reply"]


def test_mock_speech_provider_supports_legacy_methods():
    provider = MockSpeechProvider(
        transcript="legacy transcript",
        speech_audio=b"legacy speech",
    )

    assert provider.transcribe(b"input") == "legacy transcript"
    assert provider.synthesize("reply") == b"legacy speech"
