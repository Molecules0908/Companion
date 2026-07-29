from app.core.execution.task_loop import TaskExecutionLoop
from app.core.runtime.builder import build_runtime


def test_builder_injects_task_loop_with_shared_dependencies(
    tmp_path,
    monkeypatch,
):
    monkeypatch.setenv(
        "TASK_DATABASE_PATH",
        str(tmp_path / "task.db"),
    )

    runtime = build_runtime()
    orchestrator = runtime.orchestrator
    loop = orchestrator.task_execution_loop

    assert isinstance(loop, TaskExecutionLoop)
    assert loop.task_service is orchestrator.task_service
    assert loop.action_resolver is orchestrator.action_resolver
    assert loop.execution_engine is orchestrator.execution_engine
    assert (
        loop.execution_engine.task_service
        is loop.task_service
    )
