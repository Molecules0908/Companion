from copy import deepcopy

import pytest

from app.core.action import (
    ActionDecision,
    ActionResolutionError,
    ActionResolver,
    SimpleActionResolver,
)
from app.core.task import TaskStep, TaskStepStatus


def make_step(title: str = "计算 2 + 2") -> TaskStep:
    return TaskStep(
        task_id="task-1",
        title=title,
        status=TaskStepStatus.PENDING,
        order=1,
    )


def test_action_resolver_is_abstract():
    with pytest.raises(TypeError):
        ActionResolver()


def test_simple_resolver_matches_exact_title():
    step = make_step()
    original_step = deepcopy(step)
    resolver = SimpleActionResolver(
        {
            "计算 2 + 2": (
                "calculator",
                {"expression": "2 + 2"},
            )
        }
    )

    decision = resolver.resolve(step)

    assert isinstance(decision, ActionDecision)
    assert decision.step_id == step.step_id
    assert decision.tool_name == "calculator"
    assert decision.arguments == {
        "expression": "2 + 2"
    }
    assert step == original_step


def test_resolver_copies_source_rules_and_arguments():
    source_arguments: dict[str, object] = {
        "expression": "2 + 2",
    }
    rules = {
        "计算 2 + 2": (
            "calculator",
            source_arguments,
        )
    }
    resolver = SimpleActionResolver(rules)

    source_arguments["expression"] = "forged"
    rules["计算 2 + 2"] = (
        "other",
        {"value": "changed"},
    )

    decision = resolver.resolve(make_step())
    assert decision.tool_name == "calculator"
    assert decision.arguments == {
        "expression": "2 + 2"
    }


def test_each_resolution_is_independent_from_internal_rules():
    resolver = SimpleActionResolver(
        {
            "计算 2 + 2": (
                "calculator",
                {"expression": "2 + 2"},
            )
        }
    )
    step = make_step()

    first = resolver.resolve(step)
    first.arguments["expression"] = "mutated"
    second = resolver.resolve(step)

    assert first is not second
    assert first.decision_id != second.decision_id
    assert second.arguments == {
        "expression": "2 + 2"
    }


def test_resolver_requires_exact_title_match():
    resolver = SimpleActionResolver(
        {
            "计算 2 + 2": (
                "calculator",
                {"expression": "2 + 2"},
            )
        }
    )
    step = make_step("计算 2 + 2 ")

    with pytest.raises(
        ActionResolutionError,
        match=r"^No action rule for step: 计算 2 \+ 2 $",
    ):
        resolver.resolve(step)


def test_empty_resolver_rejects_unknown_step():
    resolver = SimpleActionResolver()

    with pytest.raises(ActionResolutionError) as exc_info:
        resolver.resolve(make_step("查询天气"))

    assert str(exc_info.value) == (
        "No action rule for step: 查询天气"
    )
