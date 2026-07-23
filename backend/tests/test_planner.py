import pytest

from app.core.planning import (
    Planner,
    PlanningDecision,
    SimplePlanner,
)


def test_planner_is_abstract():
    with pytest.raises(TypeError):
        Planner()


def test_simple_planner_preserves_goal_and_returns_empty_steps():
    planner = SimplePlanner()

    decision = planner.plan("Plan a trip")

    assert isinstance(decision, PlanningDecision)
    assert decision.goal == "Plan a trip"
    assert decision.steps == []


def test_simple_planner_returns_independent_decisions():
    planner = SimplePlanner()

    first = planner.plan("Plan a trip")
    second = planner.plan("Plan a trip")
    first.steps.append("Local change")

    assert first is not second
    assert first.decision_id != second.decision_id
    assert second.steps == []
