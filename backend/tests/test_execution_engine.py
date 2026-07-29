import json

import pytest

from app.core.execution import (
    ExecutionEngine,
    ExecutionRequest,
)
from app.core.task import (
    TaskExecutionStatus,
    TaskStepStatus,
)
from app.modules.task.service import TaskService
from app.modules.task.sqlite_store import SQLiteTaskStore


class RecordingToolProvider:
    def __init__(
        self,
        service: TaskService,
        step_id: str,
        *,
        result: object = "result",
        error: Exception | None = None,
    ) -> None:
        self.service = service
        self.step_id = step_id
        self.result = result
        self.error = error
        self.calls: list[
            tuple[str, dict[str, object]]
        ] = []
        self.observed_statuses: list[
            TaskExecutionStatus
        ] = []

    async def execute(
        self,
        tool_name: str,
        arguments: dict[str, object],
    ) -> object:
        current = self.service.list_executions(
            self.step_id
        )
        self.observed_statuses.append(current[-1].status)
        self.calls.append((tool_name, arguments))
        arguments["provider_mutation"] = True
        if self.error is not None:
            raise self.error
        return self.result


def make_service_and_step(
    tmp_path,
) -> tuple[TaskService, object]:
    service = TaskService(
        SQLiteTaskStore(tmp_path / "task.db")
    )
    task = service.create_task(
        "user-1",
        "Task",
        "Description.",
    )
    step = service.create_step(
        task.task_id,
        "Execute tool",
        1,
    )
    return service, step


@pytest.mark.anyio
async def test_engine_completes_string_result_after_running(
    tmp_path,
):
    service, step = make_service_and_step(tmp_path)
    provider = RecordingToolProvider(
        service,
        step.step_id,
        result="原始结果",
    )
    engine = ExecutionEngine(service, provider)
    request = ExecutionRequest(
        step_id=step.step_id,
        tool_name="echo",
        arguments={"value": "hello"},
    )

    execution = await engine.execute(request)

    assert provider.observed_statuses == [
        TaskExecutionStatus.RUNNING
    ]
    assert provider.calls[0][0] == "echo"
    assert provider.calls[0][1] is not request.arguments
    assert request.arguments == {"value": "hello"}
    assert execution.status is TaskExecutionStatus.COMPLETED
    assert execution.result == "原始结果"
    assert execution.error is None
    assert execution.finished_at is not None
    assert service.list_executions(step.step_id) == [
        execution
    ]
    assert service.get_step(step.step_id) == step
    assert step.status is TaskStepStatus.PENDING


@pytest.mark.anyio
@pytest.mark.parametrize(
    "value",
    [
        {"b": 2, "a": "你好"},
        [1, "two"],
        42,
        1.5,
        True,
        None,
    ],
)
async def test_engine_serializes_json_safe_results(
    tmp_path,
    value,
):
    service, step = make_service_and_step(tmp_path)
    provider = RecordingToolProvider(
        service,
        step.step_id,
        result=value,
    )
    engine = ExecutionEngine(service, provider)

    execution = await engine.execute(
        ExecutionRequest(
            step_id=step.step_id,
            tool_name="json-tool",
            arguments={},
        )
    )

    assert execution.status is TaskExecutionStatus.COMPLETED
    assert execution.result == json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
    )


@pytest.mark.anyio
async def test_engine_records_tool_exception_without_raising(
    tmp_path,
):
    service, step = make_service_and_step(tmp_path)
    error = RuntimeError("tool failed")
    provider = RecordingToolProvider(
        service,
        step.step_id,
        error=error,
    )
    engine = ExecutionEngine(service, provider)

    execution = await engine.execute(
        ExecutionRequest(
            step_id=step.step_id,
            tool_name="failing",
            arguments={},
        )
    )

    assert execution.status is TaskExecutionStatus.FAILED
    assert execution.result is None
    assert execution.error == "tool failed"
    assert execution.finished_at is not None
    assert service.get_step(step.step_id) == step


@pytest.mark.anyio
async def test_engine_records_serialization_failure(
    tmp_path,
):
    service, step = make_service_and_step(tmp_path)
    provider = RecordingToolProvider(
        service,
        step.step_id,
        result=object(),
    )
    engine = ExecutionEngine(service, provider)

    execution = await engine.execute(
        ExecutionRequest(
            step_id=step.step_id,
            tool_name="object-tool",
            arguments={},
        )
    )

    assert execution.status is TaskExecutionStatus.FAILED
    assert execution.result is None
    assert execution.error is not None
    assert "JSON serializable" in execution.error


@pytest.mark.anyio
async def test_engine_propagates_missing_step(tmp_path):
    service = TaskService(
        SQLiteTaskStore(tmp_path / "task.db")
    )
    provider = RecordingToolProvider(
        service,
        "missing",
    )
    engine = ExecutionEngine(service, provider)

    with pytest.raises(KeyError, match="missing"):
        await engine.execute(
            ExecutionRequest(
                step_id="missing",
                tool_name="echo",
                arguments={},
            )
        )

    assert provider.calls == []


class FailingTaskService(TaskService):
    def __init__(
        self,
        store,
        *,
        create_error: Exception | None = None,
        fail_update_at: int | None = None,
        update_error: Exception | None = None,
    ) -> None:
        super().__init__(store)
        self.create_error = create_error
        self.fail_update_at = fail_update_at
        self.update_error = update_error
        self.update_calls = 0

    def create_execution(self, step_id):
        if self.create_error is not None:
            raise self.create_error
        return super().create_execution(step_id)

    def update_execution_status(
        self,
        execution_id,
        status,
        result=None,
        error=None,
    ):
        self.update_calls += 1
        if self.update_calls == self.fail_update_at:
            assert self.update_error is not None
            raise self.update_error
        return super().update_execution_status(
            execution_id,
            status,
            result,
            error,
        )


def make_failing_service(
    tmp_path,
    **kwargs,
):
    store = SQLiteTaskStore(tmp_path / "task.db")
    service = FailingTaskService(store, **kwargs)
    task = service.create_task(
        "user-1",
        "Task",
        "Description.",
    )
    step = service.create_step(task.task_id, "Step", 1)
    return service, step


@pytest.mark.anyio
async def test_engine_propagates_execution_creation_failure(
    tmp_path,
):
    error = RuntimeError("create failed")
    service, step = make_failing_service(
        tmp_path,
        create_error=error,
    )
    provider = RecordingToolProvider(service, step.step_id)

    with pytest.raises(RuntimeError) as exc_info:
        await ExecutionEngine(service, provider).execute(
            ExecutionRequest(
                step_id=step.step_id,
                tool_name="echo",
                arguments={},
            )
        )

    assert exc_info.value is error
    assert provider.calls == []


@pytest.mark.anyio
@pytest.mark.parametrize("fail_update_at", [1, 2])
async def test_engine_propagates_status_persistence_failure(
    tmp_path,
    fail_update_at,
):
    error = RuntimeError("update failed")
    service, step = make_failing_service(
        tmp_path,
        fail_update_at=fail_update_at,
        update_error=error,
    )
    provider = RecordingToolProvider(service, step.step_id)

    with pytest.raises(RuntimeError) as exc_info:
        await ExecutionEngine(service, provider).execute(
            ExecutionRequest(
                step_id=step.step_id,
                tool_name="echo",
                arguments={},
            )
        )

    assert exc_info.value is error
    assert len(provider.calls) == (
        0 if fail_update_at == 1 else 1
    )
