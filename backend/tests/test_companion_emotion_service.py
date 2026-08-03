from datetime import UTC, datetime

import pytest

from app.modules.emotion.context import EmotionContext, EmotionContextBuilder
from app.modules.emotion.provider import EmotionProvider
from app.modules.emotion.service import EmotionService
from app.modules.emotion.state import EmotionState


class Repository:
    def __init__(self, state=None, error=None) -> None:
        self.state = state
        self.error = error
        self.mutations = 0

    def get(self, user_id):
        if self.error is not None:
            raise self.error
        return self.state if self.state and self.state.user_id == user_id else None

    def save(self, state):
        self.state = state

    def update(self, state):
        self.state = state

    def mutate(self, user_id, transition):
        self.mutations += 1
        self.state = transition(self.get(user_id))
        return self.state


def test_service_get_or_create_uses_atomic_repository_boundary() -> None:
    repository = Repository()
    now = datetime(2026, 8, 3, 12, tzinfo=UTC)
    service = EmotionService(repository, clock=lambda: now)

    state = service.get_or_create("user-a")

    assert state == EmotionState(
        user_id="user-a",
        created_at=now,
        updated_at=now,
    )
    assert repository.mutations == 1


def test_service_commits_candidate_for_same_user() -> None:
    original = EmotionState(user_id="user-a")
    repository = Repository(original)
    candidate = EmotionState(
        user_id="user-a",
        dominant_emotion="happy",
        valence=0.8,
        arousal=0.6,
        intensity=0.7,
        created_at=original.created_at,
    )

    committed = EmotionService(repository).commit_candidate(candidate)

    assert committed == candidate
    assert repository.state == candidate
    assert repository.mutations == 1


def test_service_rejects_candidate_user_mismatch() -> None:
    service = EmotionService(Repository(EmotionState(user_id="user-a")))

    with pytest.raises(ValueError, match="user_id"):
        service.commit_candidate(
            EmotionState(user_id="user-b"),
            expected_user_id="user-a",
        )


def test_provider_reads_repository_and_propagates_errors() -> None:
    state = EmotionState(user_id="user-a")
    provider = EmotionProvider(Repository(state))
    assert provider.get_emotion("user-a") is state
    assert provider.get_emotion("other") is None

    broken = EmotionProvider(Repository(error=RuntimeError("offline")))
    with pytest.raises(RuntimeError, match="offline"):
        broken.get_emotion("user-a")


def test_context_builder_creates_immutable_request_view() -> None:
    state = EmotionState(
        user_id="user-a",
        dominant_emotion="curious",
        valence=0.4,
        arousal=0.5,
        intensity=0.6,
    )

    context = EmotionContextBuilder().build(state)

    assert context == EmotionContext(
        dominant_emotion="curious",
        valence=0.4,
        arousal=0.5,
        intensity=0.6,
    )
    assert state.dominant_emotion == "curious"


def test_stale_candidate_does_not_overwrite_newer_state() -> None:
    repository = Repository()
    service = EmotionService(repository)
    base = service.get_or_create("user-a")
    newer = EmotionState(
        user_id="user-a",
        dominant_emotion="happy",
        created_at=base.created_at,
        updated_at=base.updated_at.replace(microsecond=1),
    )
    repository.state = newer
    stale_candidate = EmotionState(
        user_id="user-a",
        dominant_emotion="concerned",
        created_at=base.created_at,
        updated_at=base.updated_at.replace(microsecond=2),
    )

    result = service.commit_candidate(
        stale_candidate,
        expected_user_id="user-a",
        expected_updated_at=base.updated_at,
    )

    assert result is newer
    assert repository.state is newer
