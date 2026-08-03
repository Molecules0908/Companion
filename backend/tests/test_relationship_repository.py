from dataclasses import replace
from datetime import UTC, datetime
from concurrent.futures import ThreadPoolExecutor

import pytest

from app.modules.relationship.models import RelationshipState
from app.modules.relationship.repository import RelationshipRepository
from app.modules.relationship.sqlite_repository import (
    SQLiteRelationshipRepository,
)
from app.modules.relationship.service import RelationshipService


def test_sqlite_repository_satisfies_relationship_contract(tmp_path) -> None:
    repository = SQLiteRelationshipRepository(tmp_path / "relationship.db")
    assert isinstance(repository, RelationshipRepository)


def test_sqlite_repository_saves_and_recovers_across_instances(tmp_path) -> None:
    path = tmp_path / "relationship.db"
    state = RelationshipState(
        user_id="user-a",
        familiarity=0.4,
        trust=0.5,
        affection=0.3,
        interaction_count=7,
        last_interaction_time=datetime(2026, 8, 1, tzinfo=UTC),
    )

    SQLiteRelationshipRepository(path).save(state)

    assert SQLiteRelationshipRepository(path).get("user-a") == state


def test_sqlite_repository_updates_existing_state(tmp_path) -> None:
    repository = SQLiteRelationshipRepository(tmp_path / "relationship.db")
    state = RelationshipState(user_id="user-a")
    repository.save(state)
    updated = replace(state, familiarity=0.2, interaction_count=1)

    repository.update(updated)

    assert repository.get("user-a") == updated


def test_sqlite_repository_returns_none_for_missing_user(tmp_path) -> None:
    repository = SQLiteRelationshipRepository(tmp_path / "relationship.db")

    assert repository.get("missing") is None


def test_sqlite_repository_rejects_update_for_missing_user(tmp_path) -> None:
    repository = SQLiteRelationshipRepository(tmp_path / "relationship.db")

    with pytest.raises(KeyError, match="missing"):
        repository.update(RelationshipState(user_id="missing"))


def test_concurrent_successful_interactions_are_not_lost(tmp_path) -> None:
    repository = SQLiteRelationshipRepository(tmp_path / "relationship.db")
    service = RelationshipService(repository)

    with ThreadPoolExecutor(max_workers=8) as executor:
        states = list(
            executor.map(
                lambda _: service.record_interaction("user-a"),
                range(40),
            )
        )

    restored = repository.get("user-a")
    assert len(states) == 40
    assert restored is not None
    assert restored.interaction_count == 40
    assert restored.familiarity == pytest.approx(0.4)
