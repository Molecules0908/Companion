from dataclasses import FrozenInstanceError
from datetime import UTC, datetime

import pytest

from app.core.planning import PlanningDecision


def test_planning_decision_defaults_are_unique_and_utc_aware():
    before = datetime.now(UTC)
    first = PlanningDecision(goal="Plan a trip")
    second = PlanningDecision(goal="Plan a trip")
    after = datetime.now(UTC)

    assert first.decision_id != second.decision_id
    assert before <= first.created_at <= after
    assert first.created_at.tzinfo is UTC
    assert first.steps == []


def test_planning_decision_is_frozen():
    decision = PlanningDecision(goal="Plan a trip")

    with pytest.raises(FrozenInstanceError):
        decision.goal = "Changed"


def test_default_step_lists_are_independent():
    first = PlanningDecision(goal="First")
    second = PlanningDecision(goal="Second")

    first.steps.append("Only first")

    assert first.steps == ["Only first"]
    assert second.steps == []
    assert first.steps is not second.steps


def test_steps_are_defensively_copied():
    source = ["Research"]
    decision = PlanningDecision(
        goal="Plan a trip",
        steps=source,
    )

    source.append("Book")

    assert decision.steps == ["Research"]
    assert decision.steps is not source
