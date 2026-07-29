import pytest

from app.core.action import (
    ActionResolutionError,
    SimpleActionResolver,
)
from app.core.runtime.builder import build_runtime
from app.core.task import TaskStep, TaskStepStatus


def test_builder_injects_empty_simple_action_resolver(
    tmp_path,
    monkeypatch,
):
    monkeypatch.setenv(
        "TASK_DATABASE_PATH",
        str(tmp_path / "task.db"),
    )

    runtime = build_runtime()
    resolver = runtime.orchestrator.action_resolver
    step = TaskStep(
        task_id="task-1",
        title="未知步骤",
        status=TaskStepStatus.PENDING,
        order=1,
    )

    assert isinstance(resolver, SimpleActionResolver)
    with pytest.raises(
        ActionResolutionError,
        match="^No action rule for step: 未知步骤$",
    ):
        runtime.orchestrator.resolve_action(step)
