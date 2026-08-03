from datetime import UTC, datetime, timedelta

import pytest

from app.modules.relationship.models import RelationshipState
from app.modules.relationship.service import RelationshipService


class InMemoryRelationshipRepository:
    def __init__(self, state=None) -> None:
        self.state = state
        self.saved = []
        self.updated = []
        self.mutations = 0

    def get(self, user_id):
        if self.state is not None and self.state.user_id == user_id:
            return self.state
        return None

    def save(self, state):
        self.state = state
        self.saved.append(state)

    def update(self, state):
        if self.state is None:
            raise KeyError(state.user_id)
        self.state = state
        self.updated.append(state)

    def mutate(self, user_id, transition):
        self.mutations += 1
        previous = self.get(user_id)
        state = transition(previous)
        if previous is None:
            self.save(state)
        else:
            self.update(state)
        return state


def test_service_creates_and_persists_default_state() -> None:
    repository = InMemoryRelationshipRepository()
    service = RelationshipService(repository)

    state = service.get_or_create("user-a")

    assert state == RelationshipState(
        user_id="user-a",
        created_at=state.created_at,
        updated_at=state.updated_at,
    )
    assert repository.saved == [state]
    assert repository.mutations == 1


def test_record_interaction_updates_count_familiarity_and_utc_time() -> None:
    previous = RelationshipState(user_id="user-a", familiarity=0.4)
    repository = InMemoryRelationshipRepository(previous)
    now = datetime(2026, 8, 3, 12, 0, tzinfo=UTC)
    service = RelationshipService(repository, clock=lambda: now)

    updated = service.record_interaction("user-a")

    assert updated.interaction_count == 1
    assert updated.familiarity == pytest.approx(0.41)
    assert updated.trust == previous.trust
    assert updated.affection == previous.affection
    assert updated.last_interaction_time == now
    assert updated.updated_at == now
    assert repository.updated == [updated]


def test_record_interaction_creates_first_persisted_state() -> None:
    repository = InMemoryRelationshipRepository()
    service = RelationshipService(repository)

    state = service.record_interaction("user-a")

    assert state.interaction_count == 1
    assert state.familiarity == pytest.approx(0.01)
    assert repository.saved == [state]
    assert repository.updated == []


def test_record_interaction_caps_familiarity() -> None:
    repository = InMemoryRelationshipRepository(
        RelationshipState(user_id="user-a", familiarity=0.999)
    )

    state = RelationshipService(repository).record_interaction("user-a")

    assert state.familiarity == 1.0


def test_service_explicitly_updates_trust_and_affection() -> None:
    previous = RelationshipState(user_id="user-a")
    repository = InMemoryRelationshipRepository(previous)
    now = previous.updated_at + timedelta(seconds=1)
    service = RelationshipService(repository, clock=lambda: now)

    state = service.update_strengths("user-a", trust=0.7, affection=0.6)

    assert state.trust == 0.7
    assert state.affection == 0.6
    assert state.familiarity == previous.familiarity
    assert state.updated_at == now
    assert repository.mutations == 1
