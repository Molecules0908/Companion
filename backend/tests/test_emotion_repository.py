from dataclasses import replace

import pytest

from app.modules.emotion.repository import EmotionRepository
from app.modules.emotion.sqlite_repository import SQLiteEmotionRepository
from app.modules.emotion.state import EmotionState


def test_sqlite_emotion_repository_satisfies_contract(tmp_path) -> None:
    assert isinstance(
        SQLiteEmotionRepository(tmp_path / "emotion.db"),
        EmotionRepository,
    )


def test_sqlite_emotion_repository_isolates_users_and_recovers(tmp_path) -> None:
    path = tmp_path / "emotion.db"
    repository = SQLiteEmotionRepository(path)
    first = EmotionState(
        user_id="user-a",
        dominant_emotion="happy",
        valence=0.8,
        arousal=0.6,
        intensity=0.7,
    )
    second = EmotionState(user_id="user-b", dominant_emotion="calm")
    repository.save(first)
    repository.save(second)

    restored = SQLiteEmotionRepository(path)

    assert restored.get("user-a") == first
    assert restored.get("user-b") == second
    assert restored.get("missing") is None


def test_sqlite_emotion_repository_updates_state(tmp_path) -> None:
    repository = SQLiteEmotionRepository(tmp_path / "emotion.db")
    original = EmotionState(user_id="user-a")
    repository.save(original)
    updated = replace(
        original,
        dominant_emotion="curious",
        valence=0.4,
        arousal=0.5,
        intensity=0.6,
    )

    repository.update(updated)

    assert repository.get("user-a") == updated


def test_sqlite_emotion_repository_rejects_missing_update(tmp_path) -> None:
    repository = SQLiteEmotionRepository(tmp_path / "emotion.db")

    with pytest.raises(KeyError, match="missing"):
        repository.update(EmotionState(user_id="missing"))


def test_sqlite_emotion_repository_atomically_mutates_state(tmp_path) -> None:
    repository = SQLiteEmotionRepository(tmp_path / "emotion.db")

    created = repository.mutate(
        "user-a",
        lambda state: EmotionState(
            user_id="user-a",
            dominant_emotion="happy",
        ),
    )
    updated = repository.mutate(
        "user-a",
        lambda state: replace(
            state,
            dominant_emotion="calm",
        ),
    )

    assert created.dominant_emotion == "happy"
    assert updated.dominant_emotion == "calm"
    assert repository.get("user-a") == updated
