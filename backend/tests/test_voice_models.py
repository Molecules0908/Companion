from dataclasses import FrozenInstanceError
from datetime import UTC
from uuid import UUID

import pytest

from app.core.voice import SpeechInput, SpeechOutput, SpeechRecognitionResult


def test_speech_input_has_uuid_utc_timestamp_and_audio_snapshot():
    speech_input = SpeechInput(audio=b"audio")

    assert UUID(speech_input.input_id).version == 4
    assert speech_input.created_at.tzinfo is UTC
    assert speech_input.audio == b"audio"
    assert speech_input.user_id == "default"
    assert speech_input.format == "unknown"
    assert speech_input.audio_id == speech_input.input_id


def test_speech_input_preserves_explicit_user_and_format():
    speech_input = SpeechInput(
        audio=b"audio",
        user_id="user-1",
        format="audio/wav",
    )

    assert speech_input.user_id == "user-1"
    assert speech_input.format == "audio/wav"


def test_speech_input_is_frozen():
    speech_input = SpeechInput(audio=b"audio")

    with pytest.raises(FrozenInstanceError):
        speech_input.audio = b"changed"  # type: ignore[misc]

    with pytest.raises(FrozenInstanceError):
        speech_input.audio_id = "changed"  # type: ignore[misc]


def test_speech_recognition_result_preserves_input_association():
    result = SpeechRecognitionResult(
        input_id="input-id",
        text="hello",
        confidence=0.75,
    )

    assert UUID(result.result_id).version == 4
    assert result.created_at.tzinfo is UTC
    assert result.input_id == "input-id"
    assert result.text == "hello"
    assert result.confidence == 0.75


@pytest.mark.parametrize("confidence", [0.0, 1.0])
def test_speech_recognition_result_accepts_confidence_boundaries(
    confidence: float,
):
    result = SpeechRecognitionResult(
        input_id="input-id",
        text="hello",
        confidence=confidence,
    )

    assert result.confidence == confidence


@pytest.mark.parametrize("confidence", [-0.01, 1.01])
def test_speech_recognition_result_rejects_invalid_confidence(
    confidence: float,
):
    with pytest.raises(
        ValueError,
        match="^Voice confidence must be between 0.0 and 1.0$",
    ):
        SpeechRecognitionResult(
            input_id="input-id",
            text="hello",
            confidence=confidence,
        )


def test_speech_recognition_result_is_frozen():
    result = SpeechRecognitionResult(
        input_id="input-id",
        text="hello",
        confidence=1.0,
    )

    with pytest.raises(FrozenInstanceError):
        result.text = "changed"  # type: ignore[misc]


def test_speech_output_has_uuid_utc_timestamp_and_payload():
    output = SpeechOutput(text="reply", audio=b"speech")

    assert UUID(output.output_id).version == 4
    assert output.created_at.tzinfo is UTC
    assert output.text == "reply"
    assert output.audio == b"speech"
    assert output.audio_id == output.output_id


def test_speech_output_is_frozen():
    output = SpeechOutput(text="reply", audio=b"speech")

    with pytest.raises(FrozenInstanceError):
        output.text = "changed"  # type: ignore[misc]

    with pytest.raises(FrozenInstanceError):
        output.audio_id = "changed"  # type: ignore[misc]
