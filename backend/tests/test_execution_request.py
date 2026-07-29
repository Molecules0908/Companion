from dataclasses import FrozenInstanceError
from datetime import UTC, datetime

import pytest

from app.core.execution import ExecutionRequest


def test_execution_request_defaults_are_unique_and_utc_aware():
    before = datetime.now(UTC)
    first = ExecutionRequest(
        step_id="step-1",
        tool_name="calculator",
        arguments={"expression": "2 + 2"},
    )
    second = ExecutionRequest(
        step_id="step-1",
        tool_name="calculator",
        arguments={"expression": "2 + 2"},
    )
    after = datetime.now(UTC)

    assert first.request_id != second.request_id
    assert before <= first.created_at <= after
    assert first.created_at.tzinfo is UTC


def test_execution_request_is_frozen():
    request = ExecutionRequest(
        step_id="step-1",
        tool_name="calculator",
        arguments={},
    )

    with pytest.raises(FrozenInstanceError):
        request.tool_name = "other"


def test_execution_request_defensively_copies_arguments():
    source: dict[str, object] = {
        "expression": "2 + 2",
    }
    request = ExecutionRequest(
        step_id="step-1",
        tool_name="calculator",
        arguments=source,
    )

    source["expression"] = "forged"

    assert request.arguments == {
        "expression": "2 + 2"
    }
    assert request.arguments is not source
