from dataclasses import FrozenInstanceError

import pytest

from app.modules.relationship.context import (
    RelationshipContext,
    RelationshipContextBuilder,
)
from app.modules.relationship.models import RelationshipState
from app.modules.relationship.provider import RelationshipProvider


class Repository:
    def __init__(self, state=None, error=None) -> None:
        self.state = state
        self.error = error

    def get(self, user_id):
        if self.error is not None:
            raise self.error
        return self.state if self.state and self.state.user_id == user_id else None


def test_provider_reads_repository_without_creating_state() -> None:
    state = RelationshipState(user_id="user-a", interaction_count=3)
    provider = RelationshipProvider(Repository(state))

    assert provider.get_relationship("user-a") is state
    assert provider.get_relationship("other") is None


def test_provider_propagates_repository_errors_to_runtime_boundary() -> None:
    provider = RelationshipProvider(Repository(error=RuntimeError("offline")))

    with pytest.raises(RuntimeError, match="offline"):
        provider.get_relationship("user-a")


def test_context_builder_creates_immutable_snapshot_without_mutation() -> None:
    state = RelationshipState(
        user_id="user-a",
        familiarity=0.5,
        trust=0.4,
        affection=0.3,
        interaction_count=8,
    )

    context = RelationshipContextBuilder().build(state)

    assert context == RelationshipContext(
        familiarity=0.5,
        trust=0.4,
        affection=0.3,
        interaction_count=8,
        last_interaction_time=None,
    )
    assert state.interaction_count == 8
    with pytest.raises(FrozenInstanceError):
        context.trust = 0.9
