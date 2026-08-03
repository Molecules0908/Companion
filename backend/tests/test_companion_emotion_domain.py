from dataclasses import FrozenInstanceError
from datetime import UTC, datetime, timedelta, timezone

import pytest

from app.modules.emotion.adapter import (
    LegacyCompanionEmotion,
    LegacyEmotionAdapter,
)
from app.modules.emotion.state import EmotionState


def test_companion_emotion_has_per_user_immutable_defaults() -> None:
    state = EmotionState(user_id="user-a")

    assert state.dominant_emotion == "neutral"
    assert state.valence == 0.0
    assert state.arousal == 0.0
    assert state.intensity == 0.0
    assert state.created_at.tzinfo is UTC
    assert state.updated_at.tzinfo is UTC
    with pytest.raises(FrozenInstanceError):
        state.intensity = 0.5


@pytest.mark.parametrize(
    "emotion",
    ["neutral", "happy", "calm", "curious", "concerned", "excited", "sad"],
)
def test_companion_emotion_accepts_supported_values(emotion) -> None:
    assert EmotionState(user_id="user-a", dominant_emotion=emotion).dominant_emotion == emotion


def test_companion_emotion_rejects_unknown_emotion() -> None:
    with pytest.raises(ValueError, match="dominant_emotion"):
        EmotionState(user_id="user-a", dominant_emotion="angry")


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("valence", -1.01),
        ("valence", 1.01),
        ("arousal", -0.01),
        ("arousal", 1.01),
        ("intensity", -0.01),
        ("intensity", 1.01),
        ("intensity", float("nan")),
    ],
)
def test_companion_emotion_validates_ranges(field, value) -> None:
    with pytest.raises(ValueError):
        EmotionState(user_id="user-a", **{field: value})


def test_companion_emotion_normalizes_timestamps_to_utc() -> None:
    local = datetime(
        2026,
        8,
        3,
        12,
        tzinfo=timezone(timedelta(hours=8)),
    )

    state = EmotionState(user_id="user-a", created_at=local, updated_at=local)

    assert state.created_at.tzinfo is UTC
    assert state.updated_at.tzinfo is UTC


def test_legacy_emotion_adapts_without_becoming_a_runtime_source() -> None:
    state = LegacyEmotionAdapter().to_emotion_state(
        "user-a",
        LegacyCompanionEmotion(current="happy", intensity=0.7),
    )

    assert state.user_id == "user-a"
    assert state.dominant_emotion == "happy"
    assert state.intensity == 0.7
