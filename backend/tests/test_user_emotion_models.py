from dataclasses import FrozenInstanceError

import pytest

from app.core.emotion import EmotionDetector, EmotionState


@pytest.mark.parametrize(
    "emotion",
    ["happy", "sad", "tired", "angry", "anxious", "neutral"],
)
def test_emotion_state_accepts_supported_emotions(emotion):
    state = EmotionState(emotion=emotion, intensity=0.5)

    assert state.emotion == emotion
    assert state.intensity == 0.5


def test_emotion_state_is_frozen():
    state = EmotionState(emotion="neutral", intensity=0.0)

    with pytest.raises(FrozenInstanceError):
        state.emotion = "happy"


def test_emotion_state_rejects_unsupported_emotion():
    with pytest.raises(
        ValueError,
        match="Unsupported emotion: confused",
    ):
        EmotionState(emotion="confused", intensity=0.5)


@pytest.mark.parametrize("intensity", [-0.01, 1.01])
def test_emotion_state_rejects_out_of_range_intensity(
    intensity,
):
    with pytest.raises(
        ValueError,
        match=(
            "Emotion intensity must be between 0.0 and 1.0"
        ),
    ):
        EmotionState(
            emotion="neutral",
            intensity=intensity,
        )


@pytest.mark.parametrize("intensity", [0.0, 1.0])
def test_emotion_state_accepts_intensity_boundaries(
    intensity,
):
    assert EmotionState(
        emotion="neutral",
        intensity=intensity,
    ).intensity == intensity


def test_emotion_detector_protocol_accepts_conforming_detector():
    class FakeDetector:
        def detect(self, message: str) -> EmotionState:
            return EmotionState(
                emotion="neutral",
                intensity=0.0,
            )

    assert isinstance(FakeDetector(), EmotionDetector)
