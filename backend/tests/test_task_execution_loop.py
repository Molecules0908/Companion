from collections.abc import Iterable

import pytest

from app.core.action import (
    ActionDecision,
    ActionResolutionError,
)
from app.core.execution import ExecutionRequest
from app.core.task import (
    Task,
    TaskExecution,
    TaskExecutionStatus,
    TaskStatus,
    TaskStep,
    TaskStepStatus,
)


def make_task() -> Task:
    return Task(
        user_id="user-1",
        title="Task",
        description="Description.",
        status=TaskStatus.PENDING,
    )


def make_step(
    task_id: str,
    title: str,
    order: int,
) -> TaskStep:
    return TaskStep(
        task_id=task_id,
        title=title,
        status=TaskStepStatus.PENDING,
        order=order,
    )


class RecordingTaskService:
    def __init__(
        self,
        task: Task,
        steps: Iterable[TaskStep],
        calls: list[object],
    ) -> None:
        self.task = task
        self.steps = list(steps)
        self.calls = calls

    def get_task(self, task_id: str) -> Task:
        self.calls.append(("get_task", task_id))
        if task_id != self.task.task_id:
            raise KeyError(task_id)
        return self.task

    def list_steps(self, task_id: str) -> list[TaskStep]:
        self.calls.append(("list_steps", task_id))
        return list(self.steps)

    def list_executions(self, step_id: str):
        raise AssertionError(
            "TaskExecutionLoop must not inspect history"
        )


class RecordingResolver:
    def __init__(
        self,
        decisions: dict[str, ActionDecision],
        calls: list[object],
        *,
        error_title: str | None = None,
        error: Exception | None = None,
    ) -> None:
        self.decisions = decisions
        self.calls = calls
        self.error_title = error_title
        self.error = error

    def resolve(self, step: TaskStep) -> ActionDecision:
        self.calls.append(("resolve", step.title))
        if step.title == self.error_title:
            assert self.error is not None
            raise self.error
        return self.decisions[step.title]


class RecordingEngine:
    def __init__(
        self,
        calls: list[object],
        *,
        failed_tool: str | None = None,
        error_tool: str | None = None,
        error: Exception | None = None,
    ) -> None:
        self.calls = calls
        self.failed_tool = failed_tool
        self.error_tool = error_tool
        self.error = error
        self.requests: list[ExecutionRequest] = []

    async def execute(
        self,
        request: ExecutionRequest,
    ) -> TaskExecution:
        self.calls.append(("execute", request.tool_name))
        self.requests.append(request)
        if request.tool_name == self.error_tool:
            assert self.error is not None
            raise self.error
        status = (
            TaskExecutionStatus.FAILED
            if request.tool_name == self.failed_tool
            else TaskExecutionStatus.COMPLETED
        )
        request.arguments["engine_mutation"] = True
        return TaskExecution(
            step_id=request.step_id,
            status=status,
            result=None if status is TaskExecutionStatus.FAILED else "ok",
            error="failed" if status is TaskExecutionStatus.FAILED else None,
        )


def make_dependencies(
    step_specs: list[tuple[str, int]],
    *,
    failed_tool: str | None = None,
    resolver_error_title: str | None = None,
    resolver_error: Exception | None = None,
    engine_error_tool: str | None = None,
    engine_error: Exception | None = None,
):
    calls: list[object] = []
    task = make_task()
    steps = [
        make_step(task.task_id, title, order)
        for title, order in step_specs
    ]
    decisions = {
        step.title: ActionDecision(
            step_id=step.step_id,
            tool_name=f"tool-{step.title}",
            arguments={"title": step.title},
        )
        for step in steps
    }
    service = RecordingTaskService(task, steps, calls)
    resolver = RecordingResolver(
        decisions,
        calls,
        error_title=resolver_error_title,
        error=resolver_error,
    )
    engine = RecordingEngine(
        calls,
        failed_tool=failed_tool,
        error_tool=engine_error_tool,
        error=engine_error,
    )
    return task, steps, decisions, service, resolver, engine, calls


@pytest.mark.anyio
async def test_loop_validates_task_and_executes_stable_order():
    from app.core.execution.task_loop import TaskExecutionLoop

    (
        task,
        steps,
        decisions,
        service,
        resolver,
        engine,
        calls,
    ) = make_dependencies(
        [("third", 2), ("first", 1), ("second", 1)]
    )
    original_steps = list(steps)

    executions = await TaskExecutionLoop(
        service,
        resolver,
        engine,
    ).run(task.task_id)

    assert calls == [
        ("get_task", task.task_id),
        ("list_steps", task.task_id),
        ("resolve", "first"),
        ("execute", "tool-first"),
        ("resolve", "second"),
        ("execute", "tool-second"),
        ("resolve", "third"),
        ("execute", "tool-third"),
    ]
    assert [item.step_id for item in executions] == [
        steps[1].step_id,
        steps[2].step_id,
        steps[0].step_id,
    ]
    assert [
        (
            request.step_id,
            request.tool_name,
            request.arguments["title"],
        )
        for request in engine.requests
    ] == [
        (steps[1].step_id, "tool-first", "first"),
        (steps[2].step_id, "tool-second", "second"),
        (steps[0].step_id, "tool-third", "third"),
    ]
    assert all(
        item.status is TaskExecutionStatus.COMPLETED
        for item in executions
    )
    assert steps == original_steps
    assert service.steps == original_steps
    assert task == service.task
    assert all(
        "engine_mutation" not in decision.arguments
        for decision in decisions.values()
    )


@pytest.mark.anyio
async def test_loop_returns_a_fresh_empty_list():
    from app.core.execution.task_loop import TaskExecutionLoop

    (
        task,
        _,
        _,
        service,
        resolver,
        engine,
        calls,
    ) = make_dependencies([])
    loop = TaskExecutionLoop(service, resolver, engine)

    first = await loop.run(task.task_id)
    second = await loop.run(task.task_id)

    assert first == []
    assert second == []
    assert first is not second
    assert calls == [
        ("get_task", task.task_id),
        ("list_steps", task.task_id),
        ("get_task", task.task_id),
        ("list_steps", task.task_id),
    ]


@pytest.mark.anyio
async def test_loop_reexecutes_steps_without_reading_history():
    from app.core.execution.task_loop import TaskExecutionLoop

    (
        task,
        _,
        _,
        service,
        resolver,
        engine,
        _,
    ) = make_dependencies([("repeat", 1)])
    loop = TaskExecutionLoop(service, resolver, engine)

    first = await loop.run(task.task_id)
    second = await loop.run(task.task_id)

    assert len(first) == len(second) == 1
    assert first[0].execution_id != second[0].execution_id
    assert len(engine.requests) == 2


@pytest.mark.anyio
async def test_loop_includes_failed_execution_and_stops():
    from app.core.execution.task_loop import TaskExecutionLoop

    (
        task,
        _,
        _,
        service,
        resolver,
        engine,
        calls,
    ) = make_dependencies(
        [("one", 1), ("two", 2), ("three", 3)],
        failed_tool="tool-two",
    )

    executions = await TaskExecutionLoop(
        service,
        resolver,
        engine,
    ).run(task.task_id)

    assert [item.status for item in executions] == [
        TaskExecutionStatus.COMPLETED,
        TaskExecutionStatus.FAILED,
    ]
    assert ("resolve", "three") not in calls
    assert ("execute", "tool-three") not in calls


@pytest.mark.anyio
async def test_loop_propagates_resolver_error_and_stops():
    from app.core.execution.task_loop import TaskExecutionLoop

    error = ActionResolutionError("unresolved")
    (
        task,
        _,
        _,
        service,
        resolver,
        engine,
        calls,
    ) = make_dependencies(
        [("one", 1), ("two", 2), ("three", 3)],
        resolver_error_title="two",
        resolver_error=error,
    )

    with pytest.raises(ActionResolutionError) as exc_info:
        await TaskExecutionLoop(
            service,
            resolver,
            engine,
        ).run(task.task_id)

    assert exc_info.value is error
    assert len(engine.requests) == 1
    assert ("resolve", "three") not in calls


@pytest.mark.anyio
async def test_loop_propagates_engine_error_and_stops():
    from app.core.execution.task_loop import TaskExecutionLoop

    error = RuntimeError("persistence failed")
    (
        task,
        _,
        _,
        service,
        resolver,
        engine,
        calls,
    ) = make_dependencies(
        [("one", 1), ("two", 2), ("three", 3)],
        engine_error_tool="tool-two",
        engine_error=error,
    )

    with pytest.raises(RuntimeError) as exc_info:
        await TaskExecutionLoop(
            service,
            resolver,
            engine,
        ).run(task.task_id)

    assert exc_info.value is error
    assert len(engine.requests) == 2
    assert ("resolve", "three") not in calls


@pytest.mark.anyio
async def test_loop_propagates_missing_task_before_other_work():
    from app.core.execution.task_loop import TaskExecutionLoop

    (
        _,
        _,
        _,
        service,
        resolver,
        engine,
        calls,
    ) = make_dependencies([("one", 1)])

    with pytest.raises(KeyError, match="missing"):
        await TaskExecutionLoop(
            service,
            resolver,
            engine,
        ).run("missing")

    assert calls == [("get_task", "missing")]
    assert engine.requests == []
