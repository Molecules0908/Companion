from dataclasses import FrozenInstanceError
from datetime import UTC, datetime

import pytest

from app.core.action import ActionDecision


def test_action_decision_defaults_are_unique_and_utc_aware():
    before = datetime.now(UTC)
    first = ActionDecision(
        step_id="step-1",
        tool_name="calculator",
        arguments={"expression": "2 + 2"},
    )
    second = ActionDecision(
        step_id="step-1",
        tool_name="calculator",
        arguments={"expression": "2 + 2"},
    )
    after = datetime.now(UTC)

    assert first.decision_id != second.decision_id
    assert before <= first.created_at <= after
    assert first.created_at.tzinfo is UTC


def test_action_decision_is_frozen():
    decision = ActionDecision(
        step_id="step-1",
        tool_name="calculator",
        arguments={},
    )

    with pytest.raises(FrozenInstanceError):
        decision.tool_name = "other"


def test_action_decision_defensively_copies_arguments():
    source: dict[str, object] = {
        "expression": "2 + 2",
    }
    decision = ActionDecision(
        step_id="step-1",
        tool_name="calculator",
        arguments=source,
    )

    source["expression"] = "forged"

    assert decision.arguments == {
        "expression": "2 + 2"
    }
    assert decision.arguments is not source
